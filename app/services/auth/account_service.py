
from datetime import timedelta
import uuid

from fastapi import BackgroundTasks, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.constants import AnsiColor, String, ENV
from app.enums import NotificationType, OTPMethod, OTPPurpose
from app.models import DeletedUserTable, NotificationTable, SessionTable, SettingsTable, BackupTwoFactorTable, AccountTable
from app.schema import (
    GlobalResponse, CancelDeleteAccountRequest, DeleteAccountRequest, LoginRequest,
    LogoutRequest, LogoutAllRequest, FCMTokenRequest, AccessTokenRequest, LoginVerificationRequest
)
from app.utils import Hashing, Helpers, Generators, TimezoneHelpers
from app.dependencies.email_serivce import EmailSent
from app.services.redis_manager import redis_manager

from app.services.auth.user_verification import UserVerificationService
from app.services.auth.otp_service import OTPService

from app.services.auth.user_repository import UserRepository
from app.services.auth.token_service import TokenGenerators

from app.services.notification.noticication_services import NotificationServices, NotificationData



class AccountServices(OTPService, UserRepository, TokenGenerators):
    def __init__(
        self,
        db: Session,
        background_tasks: BackgroundTasks,
        request: Request,
        authorization: str
    ):
        OTPService.__init__(
            self,
            db=db,
            background_tasks=background_tasks,
            request=request,
            authorization=authorization
        )
        UserRepository.__init__(self, db)
        TokenGenerators.__init__(self, db)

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

    @staticmethod
    def _send_login_otp_email(email_address: str, otp: str) -> bool:
        body = f"""
        <html><body style="font-family:Arial,sans-serif;color:#333">
          <h2>Your PocketPay login verification code</h2>
          <p>Your OTP code is <strong style="font-size:24px">{otp}</strong>.</p>
          <p>This code expires in 5 minutes. If you did not request it, ignore this email.</p>
        </body></html>
        """
        return EmailSent().send_email(email_address, "Your PocketPay login OTP", body)

    async def login(
        self, 
        payload: LoginRequest
    ) -> GlobalResponse:
        """
        1. Verify user credentials (email/phone and password)
        2. Send OTP. Verification are also required for all login attempta.

        """
        try:
            email_address = payload.email_address
            phone_number = payload.phone_number
            country_code = payload.country_code
            user_password: str = payload.user_password
            device_uuid = payload.device_uuid

            user: AccountTable = self.check_user_already_exists(
                email=email_address,
                phone=phone_number,
                country_code=country_code
            )
            
            # user not found on database
            if not user:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=String.USER_NOT_FOUND
                )

            settings: SettingsTable = user.settings

            if not settings:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=String.SETTINGS_NOT_FOUND
                )

            if settings.account_locked:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail=String.ACCOUNT_LOCKED
                )

            if not user.password_hash:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=String.PASSWORD_NOT_SET
                )

            if not Hashing.verify_password(user_password, user.password_hash):
                raise HTTPException(
                    status_code=401,
                    detail=String.INVALID_PASSWORD
                )

            if not user.email_address:
                raise HTTPException(status_code=400, detail="Email address is required for login verification")

            otp = Generators.generate_otp()
            nonce = uuid.uuid4().hex

            otp_token = self._create_token(
                token_type="otp_token",
                expire_min=ENV.OTP_TOKEN_EXPIRE_MIN,
                data={
                    "account_id": user.account_id,
                    "email_address": user.email_address,
                    "device_uuid": device_uuid,
                    "device_name": payload.device_name,
                    "device_type": payload.device_type,
                    "platform": payload.platform,
                    "method": OTPMethod.EMAIL.value,
                    "purpose": OTPPurpose.LOGIN.value,
                    "nonce": nonce,
                }
            )
            await redis_manager.set(
                key=f"login_otp:{user.email_address}",
                value=otp,
                expire=ENV.OTP_TOKEN_EXPIRE_MIN * 60
            )
            self.background_tasks.add_task(self._send_login_otp_email, user.email_address, otp)

            return GlobalResponse(
                success=True,
                message="Login verification code sent to your email.",
                data={
                    "requires_2fa": True,
                    "otp_token": otp_token,
                    "method": OTPMethod.EMAIL.value,
                    "purpose": OTPPurpose.LOGIN.value,
                    "email_address": user.email_address,
                    "device_id": device_uuid,
                    "device_uuid": device_uuid,
                },
                next_step= {
                    "api": "auth/login_verification", 
                    "methode": "POST",
                    "payload": {
                        "otp_token": "str",
                        "email_address": "email_address",
                        "otp": "otp"
                    }
                }
            )
        
        except HTTPException:
            raise
        
        except Exception as e:
            self.db.rollback()
            print(f"{AnsiColor.RED}INFO{AnsiColor.RESET}:     {e}")
            raise HTTPException(status_code=500, detail=String.SERVER_ERROR)

    async def login_verification(
        self,
        payload: LoginVerificationRequest
    ) -> GlobalResponse:
        try:
            token_data = self._decode_token(payload.otp_token)

            if not token_data or token_data.get("type") != "otp_token":
                raise HTTPException(status_code=401, detail="Invalid or expired OTP token")

            if token_data.get("purpose") != OTPPurpose.LOGIN.value:
                raise HTTPException(status_code=400, detail="Invalid OTP purpose")
            
            if token_data.get("method") != OTPMethod.EMAIL.value:
                raise HTTPException(status_code=400, detail="Login OTP must be verified by email")

            account_id = token_data.get("account_id")
            email_address = token_data.get("email_address")
            device_uuid = token_data.get("device_uuid")
            
            # Device details are bound into the signed OTP token during login;
            # the client only needs to return the token, email, and OTP here.
            if (not account_id or not email_address or not device_uuid
                    or email_address.lower() != payload.email_address.lower()):
                raise HTTPException(status_code=401, detail="OTP verification details do not match")

            user = self.db.query(AccountTable).filter(
                AccountTable.account_id == account_id,
                AccountTable.email_address == email_address
            ).first()

            if not user:
                raise HTTPException(status_code=404, detail=String.USER_NOT_FOUND)

            settings: SettingsTable = user.settings

            if not settings:
                raise HTTPException(status_code=404, detail=String.SETTINGS_NOT_FOUND)
            
            if settings.account_locked:
                raise HTTPException(status_code=401, detail=String.ACCOUNT_LOCKED)

            otp_key = f"login_otp:{email_address}"

            otp_hash = await redis_manager.get(otp_key)

            if not otp_hash:
                raise HTTPException(status_code=401, detail=String.TIME_LIMET_EXPAIRE)
            
            if payload.otp != otp_hash:
                raise HTTPException(status_code=401, detail=String.INVALID_OTP)

            ip_address = self.request.client.host if self.request.client else None
            session_id = str(uuid.uuid4())

            token_claims = {
                "user_id": user.account_id,
                "account_id": user.account_id,
                "session_id": session_id,
                "email_address": user.email_address,
                "device_uuid": device_uuid,
            }
            access_token = self._create_token(
                data=token_claims,
                token_type="access",
                expire_min=ENV.ACCESS_EXPIRE
            )
            refresh_token = self._create_token(
                data=token_claims,
                token_type="refresh",
                expire_day=ENV.REFRESH_EXPIRE
            )

            session = SessionTable(
                session_id=session_id,
                account_id=user.account_id,
                fcm_token=None,
                device_uuid=device_uuid,
                device_name=token_data.get("device_name"),
                device_type=token_data.get("device_type"),
                platform=token_data.get("platform"),
                last_ip_address=ip_address,
                is_login=True,
                otp_verified=True
            )
            self.db.add(session)
            self.db.commit()

            await redis_manager.delete(otp_key)

            return GlobalResponse(
                success=True,
                message="OTP verified successfully",
                data={
                    "user_id": user.account_id,
                    "access_token": access_token,
                    "refresh_token": refresh_token,
                    "token_type": "bearer",
                    "expires_in": ENV.ACCESS_EXPIRE,
                    "email_address": user.email_address,
                    "phone_number": f"{user.country_code or ''}{user.phone_number or ''}",
                }
            )

        except HTTPException:
            raise

        except Exception as e:
            self.db.rollback()
            print(f"{AnsiColor.RED}INFO{AnsiColor.RESET}:     {e}")
            raise HTTPException(status_code=500, detail=String.SERVER_ERROR)

    def logout(
        self, 
        payload: LogoutRequest
    ) -> GlobalResponse:
        try:
            # print(f"Logout attempt: {request}")
            user_id: str = payload.user_id
            access_token: str = payload.access_token
            device_id: str = payload.device_id
            device_uuid: str = payload.device_uuid

            user_verification_service = UserVerificationService(self.db)

            user: AccountTable = user_verification_service.verify_user(
                user_id=user_id,
                access_token=access_token,
                device_id=device_id,
                device_uuid=device_uuid
            )

            # Request info
            # ip:str = request.client.host
            # user_agent:str = request.headers.get("user-agent")
            # auth:str = request.headers.get("authorization"),
            # path:str = request.url.path,
            # query:dict = dict(request.query_params),
            # cookies:dict = request.cookies

            session = self.db.query(SessionTable).filter(
                SessionTable.user_id == user_id,
                SessionTable.device_id == device_id,
                SessionTable.device_uuid == device_uuid,
                SessionTable.is_login == True
            ).first()

            if not session:
                raise HTTPException(status_code=404, detail=String.SESSION_NOT_FOUND)
            
            session.is_login = False
            session.fcm_token = None
            session.logout_at = TimezoneHelpers.utcnow()
            
            self.db.commit()
            self.db.refresh(session)

            return GlobalResponse(
                success=True,
                message=String.LOGOUT_SUCCESSFUL,
                data={}
            )
        
        except HTTPException:
            raise
        
        except Exception as e:
            self.db.rollback()
            print(f"{AnsiColor.RED}INFO{AnsiColor.RESET}:     {e}")
            raise HTTPException(status_code=500, detail=String.SERVER_ERROR)

    def logout_all(self, payload: LogoutAllRequest):
        try:
            user_id: str = payload.user_id
            access_token: str = payload.access_token
            android_id: str = payload.device_id
            android_uuid: str = payload.device_uuid

            user_verification_service = UserVerificationService(
                db=self.db,
                background_tasks=self.background_tasks,
                request=self.request,
                authorization=self.authorization
            )

            user = user_verification_service.verify_user(
                user_id=user_id,
                access_token=access_token,
                android_id=android_id,
                android_uuid=android_uuid
            )

            sessions = self.db.query(SessionTable).filter(
                SessionTable.user_id == user_id,
                SessionTable.is_login == True
            ).all()

            for session in sessions:
                session.is_login = False
                session.fcm_token = None
                session.access_token_hash = None
                session.refresh_token_hash = None
                session.logout_at = Helpers.utc6dhaka()

            self.db.commit()

            return GlobalResponse(
                success=True,
                message="All sessions logged out successfully",
                data={}
            )

        except HTTPException:
            raise

        except Exception as e:
            print(f"{AnsiColor.RED}INFO{AnsiColor.RESET}:     {e}")
            raise HTTPException(status_code=500, detail=String.SERVER_ERROR)

    def get_new_access_token(self, payload: AccessTokenRequest) -> GlobalResponse:
        try:
            # get data
            refresh_token = payload.refresh_token
            user_id = payload.user_id
            android_id = payload.device_id
            android_uuid = payload.device_uuid

            session = self.db.query(SessionTable).filter(
                SessionTable.device_id == android_id,
                SessionTable.device_uuid == android_uuid
            ).first()

            if (not session):
                raise HTTPException(status_code=404, detail=String.SESSION_NOT_FOUND)

            if (not session.is_login or not session.otp_verified):
                raise HTTPException(status_code=401, detail=String.USER_NOT_LOGIN)

            payload = self._decode_token(refresh_token)

            # check token if expired payload is Null
            if payload == None:
                raise HTTPException(status_code=401, detail="Refresh token expired")
            
            # check token type
            if payload.get("type") != "refresh":
                raise HTTPException(status_code=401, detail="Invalid token")

            access_token = self._create_token(
                expire_min=ENV.ACCESS_EXPIRE,
                data={
                    "user_id": payload.get("user_id"),
                    "email_address": payload.get("email_address"),
                    "android_id": payload.get("android_id"),
                    "android_uuid": payload.get("android_uuid")
                }
            )

            # update session
            session = self.db.query(SessionTable).filter(SessionTable.user_id == payload.get("user_id")).first()

            if session:
                session.access_token_hash = Hashing.create_hash(access_token)
                self.db.commit()
                self.db.refresh(session)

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
            print(f"{AnsiColor.RED}INFO{AnsiColor.RESET}:     {e}")
            raise HTTPException(status_code=500, detail=String.SERVER_ERROR)
    
    def receive_fcm_token(self, payload: FCMTokenRequest) -> GlobalResponse:
        try:
            # print(f"FCM token received: {request}")

            # get data
            user_id: str = payload.user_id
            access_token: str = payload.access_token
            android_id: str = payload.device_id
            android_uuid: str = payload.device_uuid
            fcm_token: str = payload.fcm_token
            
            # verify user
            user_verification_service = UserVerificationService(
                db=self.db,
                background_tasks=self.background_tasks,
                request=self.request,
                authorization=self.authorization
            )

            user = user_verification_service.verify_user(
                user_id=user_id,
                access_token=access_token,
                device_id=android_id,
                device_uuid=android_uuid
            )

            # find db
            existing = self.db.query(SessionTable).filter(
                SessionTable.user_id==user_id,
                SessionTable.device_id==android_id,
                SessionTable.device_uuid==android_uuid,
                SessionTable.is_login==True
            ).first()
            
            if existing:
                existing.fcm_token = fcm_token
                self.db.commit()
                self.db.refresh(existing)
            else:
                session = SessionTable(
                    user_id=user_id,
                    fcm_token=fcm_token
                )
                self.db.add(session)
                self.db.commit()
                self.db.refresh(session)
            
            return GlobalResponse(
                success=True,
                message="FCM token received successfully",
                data={}
            )
        
        except HTTPException:
            raise

        except Exception as e:
            self.db.rollback()
            print(f"{AnsiColor.RED}INFO{AnsiColor.RESET}:     {e}")
            raise HTTPException(status_code=500, detail=String.SERVER_ERROR)

    def delete_account(self, payload: DeleteAccountRequest):
        try:
            user_id: str = payload.user_id
            access_token: str = payload.access_token
            android_id: str = payload.device_id
            android_uuid: str = payload.device_uuid
            user_password: str = payload.user_password
            reason: str = payload.reason

            # Request info
            ip: str = self.request.client.host

            user_verification_service = UserVerificationService(self.db)

            user = user_verification_service.verify_user(
                user_id=user_id,
                access_token=access_token,
                android_id=android_id,
                android_uuid=android_uuid
            )

            # check existing delete request
            existing_request = self.db.query(DeletedUserTable).filter(
                DeletedUserTable.user_id == user.user_id,
                DeletedUserTable.is_processed == False
            ).first()
            if existing_request:
                raise HTTPException(status_code=409, detail="Delete request already submitted")

            # schedule deletion (not immediate)
            scheduled_delete_at = Helpers.utc6dhaka() + timedelta(days=7)

            delete_record = DeletedUserTable(
                user_id=user.user_id,
                full_name=user.full_name,
                email_address=user.email_address,
                country_code=user.country_code,
                phone_number=user.phone_number,
                reason=reason,
                requested_at=Helpers.utc6dhaka(),
                scheduled_delete_at=scheduled_delete_at,
                is_processed=False
            )
            self.db.add(delete_record)

            # lock account to prevent further activity
            settings = self.db.query(SettingsTable).filter(SettingsTable.user_id == user.user_id).first()
            if settings:
                settings.account_locked = True

            # logout all sessions
            sessions = self.db.query(SessionTable).filter(
                SessionTable.user_id == user.user_id,
                SessionTable.is_login == True
            ).all()
            for session in sessions:
                session.is_login = False
                session.access_token_hash = None
                session.refresh_token_hash = None
                session.fcm_token = None
                session.logout_at = Helpers.utc6dhaka()

            # user Notification
            new_notification = NotificationTable(
                target_id=user.user_id,
                type=NotificationType.ALERT,
                title="Delete Account Requested",
                body=f"We received a delete account request from IP {ip}. Your account will be removed after review."
            )
            self.db.add(new_notification)

            # real time notification
            notificationServices = NotificationServices(
                db=self.db,
                background_tasks=self.background_tasks
            )

            notificationServices.send_notification(
                data=NotificationData(
                    target_id=user.user_id,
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
            self.db.refresh(new_notification)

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
            print(f"{AnsiColor.RED}INFO{AnsiColor.RESET}:     {e}")
            raise HTTPException(status_code=500, detail=String.SERVER_ERROR)

    def cancel_delete_account(self, payload: CancelDeleteAccountRequest) -> GlobalResponse:
        try:
            user_id: str = payload.user_id
            access_token: str = payload.access_token
            android_id: str = payload.device_id
            android_uuid: str = payload.device_uuid
            user_password: str = payload.user_password

            user_verification_service = UserVerificationService(self.db)

            user = user_verification_service.verify_user(
                user_id=user_id,
                access_token=access_token,
                android_id=android_id,
                android_uuid=android_uuid
            )

            delete_request = self.db.query(DeletedUserTable).filter(
                DeletedUserTable.user_id == user_id,
                DeletedUserTable.is_processed == False
            ).first()

            if not delete_request:
                raise HTTPException(
                    status_code=404,
                    detail="Delete request not found"
                )

            self.db.delete(delete_request)

            settings = self.db.query(SettingsTable).filter(
                SettingsTable.user_id == user_id
            ).first()

            if settings:
                settings.account_locked = False

            self.db.commit()

            return GlobalResponse(
                success=True,
                message="Delete request cancelled successfully",
                data={}
            )

        except HTTPException:
            raise

        except Exception as e:
            self.db.rollback()
            print(f"{AnsiColor.RED}INFO{AnsiColor.RESET}:     {e}")
            raise HTTPException(status_code=500, detail=String.SERVER_ERROR)



