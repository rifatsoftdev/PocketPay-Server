
from datetime import timedelta

from fastapi import BackgroundTasks, HTTPException, Request, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from typing import List

from app.core.logger import app_logger
from app.core.redis.redis_manager import redis_manager
from app.core.otp.exceptions import OTPBlocked, OTPError, OTPExpired, OTPInvalid, OTPLocked, OTPResendCooldown
from app.core.otp.manager import OTPManager

from app.constants import String, ENV
from app.enums import NotificationType, OTPMethod, OTPPurpose
from app.models import DeletedUserTable, SessionTable, SettingsTable, BackupTwoFactorTable, AccountTable, CountryTable, AdminTable
from app.schema import *
from admin.schema.admin_schema import *
from app.utils import Hashing, Generators, TimezoneHelpers, Validator

from app.services.auth.user_repository import UserRepository
from app.services.auth.token_service import TokenService
from app.services.auth.auth_settings import require_login_enabled
from app.services.notification.notification_services import NotificationServices, NotificationData, NotificationEvent



class AccountServices(UserRepository):
    def __init__(
        self,
        db: Session,
        background_tasks: BackgroundTasks,
        request: Request,
    ):
        self.background_tasks = background_tasks
        self.request = request
        UserRepository.__init__(self, db)
        self.otp_manager = OTPManager(
            expiry=ENV.JWT_OTP_TOKEN_EXPIRE_MIN * 60,
        )

    @staticmethod
    def _otp_http_exception(exc: OTPError) -> HTTPException:
        if isinstance(exc, OTPExpired):
            return HTTPException(status_code=400, detail="OTP expired or was not requested")
        
        if isinstance(exc, OTPInvalid):
            return HTTPException(status_code=400, detail=String.INVALID_OTP)
        
        if isinstance(exc, (OTPBlocked, OTPLocked, OTPResendCooldown)):
            return HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Please wait {exc.retry_after} seconds before trying again",
            )
        
        return HTTPException(status_code=400, detail="OTP request failed")

    @staticmethod
    def _normalize_tfa_method(method_type) -> str:
        return method_type.value if hasattr(method_type, "value") else str(method_type).lower()

    @staticmethod
    def _mask_email(email_address: str | None) -> str | None:
        if not email_address or "@" not in email_address:
            return None

        local_part, domain = email_address.split("@", 1)
        if not local_part:
            return f"***@{domain}"

        visible_count = 2 if len(local_part) > 2 else 1

        return f"{local_part[:visible_count]}***@{domain}"

    @staticmethod
    def _mask_phone(phone_number: str | None) -> str | None:
        if not phone_number:
            return None

        if len(phone_number) <= 4:
            return "*" * len(phone_number)

        visible_prefix = min(4, len(phone_number) - 2)

        return f"{phone_number[:visible_prefix]}{'*' * (len(phone_number) - visible_prefix - 2)}{phone_number[-2:]}"

    def _masked_tfa_destination(self, method_type: str, method: BackupTwoFactorTable, user: AccountTable) -> str | None:
        delivery_address = method.delivery_address

        if method_type == "email":
            return self._mask_email(delivery_address or user.email_address)

        if method_type == "sms":
            phone_number = delivery_address or f"{user.country_code or ''}{user.phone_number or ''}" or None
            
            return self._mask_phone(phone_number)

        return None

    def _contact_change_user(self) -> AccountTable:
        request_user = getattr(self.request.state, "user", None)
        
        if not request_user:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=String.USER_NOT_LOGIN)

        # UserAuthMiddleware closes its own database session before the endpoint
        # service runs. Re-load the account in this service's active session so
        # contact changes and refresh() operate on a persistent ORM instance.
        user = self.db.query(AccountTable).filter(
            AccountTable.account_id == request_user.account_id
        ).first()

        if not user:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=String.USER_NOT_LOGIN)
        
        return user

    @staticmethod
    def _check_current_password(user: AccountTable, password: str) -> None:
        if not user.password_hash or not Hashing.verify_password(password, user.password_hash):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=String.INVALID_PASSWORD)

    def _check_email_available(self, email_address: str, account_id: str) -> None:
        existing = self.db.query(AccountTable).filter(
            AccountTable.email_address.ilike(email_address),
            AccountTable.account_id != account_id,
        ).first()
        
        if existing:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email address is already in use")

    async def change_email(self, payload: ChangeEmailRequest) -> GlobalResponse:
        """Start an email change; the new address must be verified before updating."""
        try:
            user = self._contact_change_user()
            self._check_current_password(user, payload.user_password)
            new_email = str(payload.new_email_address).strip().lower()
            if new_email == user.email_address.lower():
                raise HTTPException(status_code=400, detail="New email matches the current email")
            self._check_email_available(new_email, user.account_id)

            otp: str = Generators.generate_otp()
            await self.otp_manager.store_otp(
                account_id=user.account_id,
                purpose=OTPPurpose.CHANGE_EMAIL.value,
                code=otp,
            )
            await redis_manager.set(
                key=f"account_contact_change:{user.account_id}:email",
                value={"new_email_address": new_email},
                expire=ENV.JWT_OTP_TOKEN_EXPIRE_MIN * 60,
            )

            NotificationServices(
                db=self.db,
                background_tasks=self.background_tasks,
            ).send_notification(
                NotificationData(
                    account_id=user.account_id,
                    email_address=new_email,
                    notification_event=NotificationEvent.VERIFICATION_OTP,
                    template_context={
                        "name": user.user_profile.full_name if user.user_profile else "PocketPay user",
                        "otp": otp,
                        "expires_in": ENV.JWT_OTP_TOKEN_EXPIRE_MIN
                    },
                    send_email=True,
                )
            )
            self.db.commit()

            app_logger.info("Email change verification requested: account_id=%s", user.account_id)

            return GlobalResponse(
                success=True,
                message="Verification code sent to the new email address",
                data={"email_address": self._mask_email(new_email), "expires_in_minutes": ENV.JWT_OTP_TOKEN_EXPIRE_MIN},
            )

        except HTTPException:
            raise

        except OTPError as exc:
            raise self._otp_http_exception(exc) from exc

        except Exception as e:
            self.db.rollback()
            app_logger.exception("Email change request failed")
            raise HTTPException(status_code=500, detail=String.SERVER_ERROR)

    async def verify_email_change(self, otp: str) -> GlobalResponse:
        try:
            user = self._contact_change_user()
            key = f"account_contact_change:{user.account_id}:email"
            challenge = await redis_manager.get(key)

            if not challenge:
                raise HTTPException(status_code=400, detail="Email change code expired or was not requested")

            await self.otp_manager.verify(
                account_id=user.account_id,
                purpose=OTPPurpose.CHANGE_EMAIL.value,
                code=otp,
                consume=False,
            )

            new_email = challenge.get("new_email_address")
            if not new_email:
                await redis_manager.delete(key)
                await self.otp_manager.delete_otp(user.account_id, OTPPurpose.CHANGE_EMAIL.value)
                raise HTTPException(status_code=400, detail="Email change request is invalid")
            self._check_email_available(new_email, user.account_id)

            previous_email = user.email_address
            user.email_address = new_email
            self.db.commit()
            self.db.refresh(user)
            await redis_manager.delete(key)
            await self.otp_manager.delete_otp(user.account_id, OTPPurpose.CHANGE_EMAIL.value)
            app_logger.info("Account email changed: account_id=%s", user.account_id)

            if previous_email:
                NotificationServices(
                    db=self.db,
                    background_tasks=self.background_tasks,
                ).send_notification(
                    NotificationData(
                        account_id=user.account_id,
                        email_address=user.email_address,
                        notification_event=NotificationEvent.EMAIL_CHANGE,
                        template_context={
                            "name": user.user_profile.full_name if user.user_profile else "PocketPay user",
                            "new_email": new_email,
                        },
                        notification_type=NotificationType.ALERT,
                        send_email=True,
                        send_push=True,
                    )
                )
                self.db.commit()

            return GlobalResponse(
                success=True,
                message="Email address changed successfully",
                data={"email_address": user.email_address},
            )
        except IntegrityError:
            self.db.rollback()
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email address is already in use")

        except HTTPException:
            raise

        except OTPError as exc:
            raise self._otp_http_exception(exc) from exc

        except Exception as e:
            self.db.rollback()
            app_logger.exception("Email change verification failed")
            raise HTTPException(status_code=500, detail=String.SERVER_ERROR)

    async def change_phone(self, payload: ChangePhoneRequest) -> GlobalResponse:
        """Start a phone change, authorized by an OTP sent to the current email."""
        try:
            user = self._contact_change_user()
            self._check_current_password(user, payload.user_password)
            if not user.email_address:
                raise HTTPException(status_code=400, detail="A registered email is required to authorize this change")

            country_code = payload.country_code.strip()
            if not country_code.startswith("+"):
                country_code = f"+{country_code}"
            country = self.db.query(CountryTable).filter(CountryTable.country_code == country_code).first()
            if not country:
                raise HTTPException(status_code=400, detail="Invalid country code")

            phone_number = payload.phone_number.strip()
            if not Validator.validate_phone(country_code + phone_number, country.country_iso):
                raise HTTPException(status_code=400, detail=String.INVALID_PHONE_NUMBER)

            duplicate = self.db.query(AccountTable).filter(
                AccountTable.phone_number == phone_number,
                AccountTable.account_id != user.account_id,
            ).first()

            if duplicate:
                raise HTTPException(status_code=409, detail="Phone number is already in use")
            if phone_number == user.phone_number and country_code == user.country_code:
                raise HTTPException(status_code=400, detail="New phone number matches the current phone number")

            otp = Generators.generate_otp()
            await self.otp_manager.store_otp(
                account_id=user.account_id,
                purpose="change_phone",
                code=otp,
            )
            await redis_manager.set(
                key=f"account_contact_change:{user.account_id}:phone",
                value={"phone_number": phone_number, "country_code": country_code},
                expire=ENV.JWT_OTP_TOKEN_EXPIRE_MIN * 60,
            )

            NotificationServices(
                db=self.db,
                background_tasks=self.background_tasks,
            ).send_notification(
                NotificationData(
                    account_id=user.account_id,
                    email_address=user.email_address,
                    notification_event=NotificationEvent.VERIFICATION_OTP,
                    template_context={
                        "name": user.user_profile.full_name if user.user_profile else "PocketPay user",
                        "otp": otp,
                        "expires_in": ENV.JWT_OTP_TOKEN_EXPIRE_MIN
                    },
                    send_sms=True,
                )
            )
            self.db.commit()

            app_logger.info("Phone change verification requested: account_id=%s", user.account_id)

            return GlobalResponse(
                success=True,
                message="Verification code sent to your current email address",
                data={"email_address": self._mask_email(user.email_address), "expires_in_minutes": ENV.JWT_OTP_TOKEN_EXPIRE_MIN},
            )

        except HTTPException:
            raise

        except OTPError as exc:
            raise self._otp_http_exception(exc) from exc

        except Exception as e:
            self.db.rollback()
            app_logger.exception("Phone change request failed")
            raise HTTPException(status_code=500, detail=String.SERVER_ERROR)

    async def verify_phone_change(self, otp: str) -> GlobalResponse:
        try:
            user = self._contact_change_user()
            key = f"account_contact_change:{user.account_id}:phone"
            challenge = await redis_manager.get(key)

            if not challenge:
                raise HTTPException(status_code=400, detail="Phone change code expired or was not requested")

            await self.otp_manager.verify(
                account_id=user.account_id,
                purpose="change_phone",
                code=otp,
                consume=False,
            )

            phone_number = challenge.get("phone_number")
            country_code = challenge.get("country_code")

            if not phone_number or not country_code:
                await redis_manager.delete(key)
                await self.otp_manager.delete_otp(user.account_id, "change_phone")
                raise HTTPException(status_code=400, detail="Phone change request is invalid")

            duplicate = self.db.query(AccountTable).filter(
                AccountTable.phone_number == phone_number,
                AccountTable.account_id != user.account_id,
            ).first()
            if duplicate:
                raise HTTPException(status_code=409, detail="Phone number is already in use")

            user.phone_number = phone_number
            user.country_code = country_code
            self.db.commit()
            self.db.refresh(user)
            await redis_manager.delete(key)
            await self.otp_manager.delete_otp(user.account_id, "change_phone")

            NotificationServices(
                db=self.db,
                background_tasks=self.background_tasks,
            ).send_notification(
                NotificationData(
                    account_id=user.account_id,
                    email_address=user.email_address,
                    phone_number=f"{user.country_code}{user.phone_number}",
                    notification_event=NotificationEvent.PHONE_CHANGED,
                    notification_type=NotificationType.ALERT,
                    send_email=True,
                    send_sms=True,
                    send_push=True,
                )
            )
            self.db.commit()

            app_logger.info("Account phone number changed: account_id=%s", user.account_id)

            return GlobalResponse(
                success=True,
                message="Phone number changed successfully",
                data={"phone_number": f"{user.country_code}{user.phone_number}"},
            )

        except IntegrityError:
            self.db.rollback()
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Phone number is already in use")

        except HTTPException:
            raise

        except OTPError as exc:
            raise self._otp_http_exception(exc) from exc

        except Exception as exc:
            self.db.rollback()
            app_logger.exception("Phone change verification failed")
            raise HTTPException(status_code=500, detail=String.SERVER_ERROR)

    def logout(self) -> GlobalResponse:
        try:
            user_agent: str = self.request.headers.get("User-Agent")
            device_uuid: str = self.request.headers.get("X-Device-UUID")
            device_name: str = self.request.headers.get("X-Device-Name")
            device_type: str = self.request.headers.get("X-Device-Type")
            platform: str = self.request.headers.get("X-Platform")
            user: AccountTable = self.request.state.user

            # Request info
            # ip:str = request.client.host
            # user_agent:str = request.headers.get("user-agent")
            # auth:str = request.headers.get("authorization"),
            # path:str = request.url.path,
            # query:dict = dict(request.query_params),
            # cookies:dict = request.cookies

            session = self.db.query(SessionTable).filter(
                SessionTable.account_id == user.account_id,
                SessionTable.device_uuid == device_uuid,
                SessionTable.device_name == device_name,
                SessionTable.device_type == device_type,
                SessionTable.platform == platform,
                SessionTable.is_login == True
            ).first()

            if not session:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=String.SESSION_NOT_FOUND
                )

            session.is_login = False
            session.fcm_token = None
            session.logout_at = TimezoneHelpers.utcnow()

            self.db.commit()
            self.db.refresh(session)
            app_logger.info("User logged out: account_id=%s", user.account_id)

            return GlobalResponse(
                success=True,
                message=String.LOGOUT_SUCCESSFUL,
                data={}
            )

        except HTTPException:
            raise

        except Exception as e:
            self.db.rollback()
            app_logger.exception("User logout failed")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=String.SERVER_ERROR
            )

    def logout_all(self):
        try:
            user_agent: str = self.request.headers.get("User-Agent")
            device_uuid: str = self.request.headers.get("X-Device-UUID")
            device_name: str = self.request.headers.get("X-Device-Name")
            device_type: str = self.request.headers.get("X-Device-Type")
            platform: str = self.request.headers.get("X-Platform")
            user: AccountTable = self.request.state.user

            sessions: List[SessionTable] = user.sessions

            for session in sessions:
                session.is_login = False
                session.fcm_token = None
                session.logout_at = TimezoneHelpers.utcnow()

            self.db.commit()
            app_logger.info("All user sessions logged out: account_id=%s count=%s", user.account_id, len(sessions))

            return GlobalResponse(
                success=True,
                message="All sessions logged out successfully",
                data={}
            )

        except HTTPException:
            raise

        except Exception as e:
            app_logger.exception("Logout of all user sessions failed")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=String.SERVER_ERROR
            )

    def refresh_access_token(self, payload: AccessTokenRequest) -> GlobalResponse:
        try:
            require_login_enabled(self.db)
            user_agent: str = self.request.headers.get("User-Agent")
            device_uuid: str = self.request.headers.get("X-Device-UUID")
            device_name: str = self.request.headers.get("X-Device-Name")
            device_type: str = self.request.headers.get("X-Device-Type")
            platform: str = self.request.headers.get("X-Platform")
            # user: AccountTable = self.request.state.user
            refresh_token = payload.refresh_token

            tokenService = TokenService()

            payload: dict = tokenService.decode_token(refresh_token)

            # check token if expired payload is Null
            if payload == None:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail=String.REFRESH_TOKEN_EXPIRED
                )

            # check token type
            if payload.get("type") != "refresh":
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid token"
                )

            session: SessionTable = self.db.query(SessionTable).filter(
                SessionTable.account_id == payload.get("sub"),
                SessionTable.device_uuid == device_uuid,
                SessionTable.device_name == device_name,
                SessionTable.device_type == device_type,
                SessionTable.platform == platform,
                SessionTable.is_login == True,
            ).first()

            if (not session):
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=String.SESSION_NOT_FOUND
                )

            if (not session.is_login or not session.otp_verified):
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail=String.USER_NOT_LOGIN
                )


            access_token: str = tokenService.create_access_token(
                token_id="",
                account_id=payload.get("sub"),
                session_id=payload.get("sid"),
            )
            app_logger.debug("User access token refreshed: account_id=%s", payload.get("sub"))

            return GlobalResponse(
                success=True,
                message="Access token refreshed successfully",
                data={
                    "access_token": access_token
                }
            )

        except HTTPException:
            raise

        except Exception as e:
            self.db.rollback()
            app_logger.exception("Access token refresh failed")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=String.SERVER_ERROR
            )

    def receive_fcm_token(self, payload: FCMTokenRequest) -> GlobalResponse:
        try:
            user_agent: str = self.request.headers.get("User-Agent")
            device_uuid: str = self.request.headers.get("X-Device-UUID")
            device_name: str = self.request.headers.get("X-Device-Name")
            device_type: str = self.request.headers.get("X-Device-Type")
            platform: str = self.request.headers.get("X-Platform")
            authenticated_user: AccountTable = getattr(self.request.state, "user", None)
            authenticated_session: SessionTable = getattr(self.request.state, "session", None)
            fcm_token: str = payload.fcm_token

            if not authenticated_user or not authenticated_session:
                raise HTTPException(
                    status_code=404,
                    detail=String.SESSION_NOT_FOUND
                )

            # Auth middleware owns a separate SQLAlchemy session. Reload the
            # authenticated session into this service's session before updating it.
            session = self.db.query(SessionTable).filter(
                SessionTable.session_id == authenticated_session.session_id,
                SessionTable.account_id == authenticated_user.account_id,
            ).one_or_none()
            
            if session is None:
                raise HTTPException(
                    status_code=404,
                    detail=String.SESSION_NOT_FOUND
                )

            session.fcm_token = fcm_token
            self.db.commit()
            self.db.refresh(session)
            app_logger.info("FCM token updated: account_id=%s", authenticated_user.account_id)

            return GlobalResponse(
                success=True,
                message="FCM token received successfully",
                data={}
            )

        except HTTPException:
            raise

        except Exception as e:
            self.db.rollback()
            app_logger.exception("FCM token update failed")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=String.SERVER_ERROR
            )

    def delete_account(self, payload: DeleteAccountRequest):
        try:
            user_agent: str = self.request.headers.get("User-Agent")
            device_uuid: str = self.request.headers.get("X-Device-UUID")
            device_name: str = self.request.headers.get("X-Device-Name")
            device_type: str = self.request.headers.get("X-Device-Type")
            platform: str = self.request.headers.get("X-Platform")
            user: AccountTable = self.request.state.user
            user_password: str = payload.user_password
            reason: str = payload.reason

            if not Hashing.verify_password(user_password, user.password_hash):
                raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=String.INVALID_PASSWORD)

            # Request info
            ip: str = self.request.client.host


            # check existing delete request
            existing_request = self.db.query(DeletedUserTable).filter(
                DeletedUserTable.account_id == user.account_id,
                DeletedUserTable.is_processed == False
            ).first()

            if existing_request:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Delete request already submitted"
                )

            # schedule deletion (not immediate)
            scheduled_delete_at = TimezoneHelpers.utcnow() + timedelta(days=7)

            delete_record = DeletedUserTable(
                account_id=user.account_id,
                full_name=user.user_profile.full_name if user.user_profile else "",
                email_address=user.email_address,
                country_code=user.country_code,
                phone_number=user.phone_number,
                reason=reason,
                requested_at=TimezoneHelpers.utcnow(),
                scheduled_delete_at=scheduled_delete_at,
                is_processed=False
            )
            self.db.add(delete_record)

            # lock account to prevent further activity
            settings = self.db.query(SettingsTable).filter(SettingsTable.account_id == user.account_id).first()
            if settings:
                settings.account_locked = True

            # logout all sessions
            self.logout_all()

            # user Notification
            # real time notification
            notificationServices = NotificationServices(
                db=self.db,
                background_tasks=self.background_tasks
            )

            notificationServices.send_notification(
                notification_data=NotificationData(
                    target_id=user.account_id,
                    type=NotificationType.ALERT,
                    title="Delete Account Requested",
                    template="admin.custom",
                    context={
                        "body": f"We received a delete account request from IP {ip}. Your account will be removed after review.",
                    },
                    push=True,
                    email=True,
                    sms=False
                )
            )

            self.db.commit()
            self.db.refresh(delete_record)
            app_logger.info("Account deletion requested: account_id=%s request_id=%s", user.account_id, delete_record.id)

            return GlobalResponse(
                success=True,
                message="Delete request submitted successfully",
                data={
                    "scheduled_delete_at": scheduled_delete_at
                }
            )

        except HTTPException:
            raise

        except Exception as e:
            self.db.rollback()
            app_logger.exception("Account deletion request failed")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=String.SERVER_ERROR
            )

    # def cancel_delete_account(self, payload: CancelDeleteAccountRequest) -> GlobalResponse:
    #     try:
    #         user_id: str = payload.user_id
    #         access_token: str = payload.access_token
    #         android_id: str = payload.device_id
    #         android_uuid: str = payload.device_uuid
    #         user_password: str = payload.user_password

    #         user_verification_service = UserVerificationService(self.db)

    #         user = user_verification_service.verify_user(
    #             user_id=user_id,
    #             access_token=access_token,
    #             android_id=android_id,
    #             android_uuid=android_uuid
    #         )

    #         delete_request = self.db.query(DeletedUserTable).filter(
    #             DeletedUserTable.user_id == user_id,
    #             DeletedUserTable.is_processed == False
    #         ).first()

    #         if not delete_request:
    #             raise HTTPException(
    #                 status_code=status.HTTP_404_NOT_FOUND,
    #                 detail="Delete request not found"
    #             )

    #         self.db.delete(delete_request)

    #         settings = self.db.query(SettingsTable).filter(
    #             SettingsTable.user_id == user_id
    #         ).first()

    #         if settings:
    #             settings.account_locked = False

    #         self.db.commit()

    #         return GlobalResponse(
    #             success=True,
    #             message="Delete request cancelled successfully",
    #             data={}
    #         )

    #     except HTTPException:
    #         raise

    #     except Exception as e:
    #         self.db.rollback()
    #         app_logger.error(e)
            # raise HTTPException(
            #         status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            #         detail=String.SERVER_ERROR
            #     )


class AccountServicesAdmin():
    def __init__(
        self,
        db: Session,
        background_tasks: BackgroundTasks,
        request: Request,
    ):
        self.db = db
        self.background_tasks = background_tasks
        self.request = request
        self.otp_manager = OTPManager(
            expiry=ENV.JWT_OTP_TOKEN_EXPIRE_MIN * 60,
        )

    def admin_logout(
        self
    ) -> GlobalResponse:
        try:
            authorization: str = self.request.headers.get("Authorization")
            user_agent: str = self.request.headers.get("User-Agent")
            device_uuid: str = self.request.headers.get("X-Device-UUID")
            device_name: str = self.request.headers.get("X-Device-Name")
            device_type: str = self.request.headers.get("X-Device-Type")
            platform: str = self.request.headers.get("X-Platform")
            admin: AdminTable = self.request.state.admin


            session: SessionTable = self.db.query(SessionTable).filter(
                SessionTable.admin_id == admin.admin_id,
                SessionTable.device_uuid == device_uuid,
                SessionTable.device_name == device_name,
                SessionTable.device_type == device_type,
                SessionTable.platform == platform,
            ).first()

            if session:
                session.logout_at = datetime.now(timezone.utc)
                session.is_login = False
                self.db.commit()
            app_logger.info("Admin logout completed: admin_id=%s", admin.admin_id)

            # 2️⃣ Response + cookie clear
            response = JSONResponse({
                "success": True,
                "message": "Logged out successfully"
            })

            response.delete_cookie("admin_access_token")
            response.delete_cookie("admin_refresh_token")

            return response
        
        except HTTPException:
            raise
        
        except Exception as e:
            app_logger.exception("Admin logout failed")
            raise HTTPException(status_code=500, detail="Internal server error")
            
    def refresh_access_token(
        self,
        payload: AdminRefreshTokenRequest
    ) -> GlobalResponse:
        try:
            device_uuid: str = self.request.headers.get("X-Device-UUID")
            device_name: str = self.request.headers.get("X-Device-Name")
            device_type: str = self.request.headers.get("X-Device-Type")
            platform: str = self.request.headers.get("X-Platform")
            refresh_token = payload.refresh_token

            if not refresh_token:
                raise HTTPException(status_code=400, detail="Refresh token is required")
            
            if not all((device_uuid, device_name, device_type, platform)):
                raise HTTPException(status_code=401, detail="Device headers are required")

            token_service = TokenService()
            token_payload = token_service.decode_token(refresh_token)

            if not token_payload:
                raise HTTPException(status_code=401, detail="Invalid or expired refresh token")

            if token_payload.get("type") != "refresh":
                raise HTTPException(status_code=401, detail="Invalid token type")

            admin_id = token_payload.get("sub")

            if not admin_id:
                raise HTTPException(status_code=401, detail="Invalid token payload")

            admin = self.db.query(AdminTable).filter(AdminTable.admin_id == admin_id).first()
            
            if not admin:
                raise HTTPException(status_code=404, detail="Admin not found")
            
            if not admin.is_active:
                raise HTTPException(status_code=403, detail="Admin account is inactive")

            token_device_uuid = token_payload.get("device_uuid")
            if token_device_uuid and token_device_uuid != device_uuid:
                raise HTTPException(status_code=401, detail=String.INVALID_TOKEN)

            session_query = self.db.query(SessionTable).filter(
                SessionTable.admin_id == admin_id,
                SessionTable.device_uuid == (token_device_uuid or device_uuid),
                SessionTable.is_login.is_(True),
            )

            token_session_id = token_payload.get("sid")
            if token_session_id:
                session_query = session_query.filter(SessionTable.session_id == token_session_id)
            session = session_query.first()
            if not session:
                raise HTTPException(status_code=401, detail="Session not found or expired")

            access_token = token_service.create_access_token(
                account_id=admin.admin_id,
                token_id=session.session_id,
                session_id=session.session_id,
            )
            

            response = JSONResponse(
                content={
                    "success": True,
                    "message": "Token refreshed successfully",
                    "data": {
                        "access_token": access_token,
                    }
                }
            )

            response.set_cookie(
                key="admin_access_token",
                value=access_token,
                httponly=False,
                secure=False,
                samesite="lax",
                max_age=60 * ENV.JWT_ACCESS_EXPIRE_MIN,
            )

            return response

        except HTTPException:
            raise
        
        except Exception as e:
            app_logger.exception("Admin token refresh failed")
            raise HTTPException(status_code=500, detail="Internal server error")

    def change_own_password(self, payload: AdminPasswordUpdateRequest) -> GlobalResponse:
        try:
            current_admin: AdminTable = getattr(self.request.state, "admin", None)
            if not current_admin or payload.admin_id != current_admin.admin_id:
                raise HTTPException(status_code=404, detail="Admin not found")
            if not payload.current_password:
                raise HTTPException(status_code=400, detail="Current password is required")
            # Verify current password
            if not Hashing.verify_password(payload.current_password, current_admin.password_hash):
                raise HTTPException(status_code=401, detail="Current password is incorrect")
            
            # Update password
            current_admin.password_hash = Hashing.create_hash(payload.new_password)
            current_admin.updated_at = datetime.now(timezone.utc)
            
            # Invalidate all sessions except current
            self.db.query(SessionTable).filter(
                SessionTable.admin_id == current_admin.admin_id,
                SessionTable.is_login.is_(True)
            ).update({
                "is_login": False,
                "logout_at": datetime.now(timezone.utc)
            })
            
            self.db.commit()
            app_logger.info("Admin password changed: admin_id=%s", current_admin.admin_id)
            
            return GlobalResponse(
                success=True,
                message="Password changed successfully. Please login again.",
                data={}
            )
            
        except HTTPException:
            raise
        
        except Exception as e:
            app_logger.exception("Admin password change failed")
            raise HTTPException(status_code=500, detail="Internal server error")

    