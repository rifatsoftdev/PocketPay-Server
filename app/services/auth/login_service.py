from typing import List
from fastapi import BackgroundTasks, HTTPException, Request, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_, func, desc

from app.core.logger import app_logger
from app.core.otp.exceptions import (
    OTPBlocked, OTPError,  OTPExpired,
    OTPInvalid, OTPLocked, OTPResendCooldown,
)
from app.core.otp.manager import OTPManager

from app.constants import String, ENV
from app.enums import OTPMethod, OTPPurpose, NotificationType
from app.models import SessionTable, SettingsTable, AccountTable, UserProfileTable
from app.schema import (
    GlobalResponse, LoginRequest, LoginVerificationRequest, LoginOTPResendRequest
)
from app.models.admin_table import AdminTable, AdminRole, ROLE_PERMISSIONS, AdminPermissions

from admin.schema.admin_schema import *
from app.utils import Hashing, Helpers, Generators, TimezoneHelpers
from app.services.auth.user_repository import UserRepository
from app.services.auth.token_service import TokenService
from app.services.auth.auth_settings import require_login_enabled
from app.services.notification.notification_services import NotificationServices, NotificationData, NotificationEvent



class LoginServices(UserRepository):
    def __init__(
        self,
        db: Session,
        background_tasks: BackgroundTasks,
        request: Request,
    ):
        UserRepository.__init__(self, db)
        self.background_tasks = background_tasks
        self.request = request
        self.otp_manager = OTPManager(
            expiry=ENV.JWT_OTP_TOKEN_EXPIRE_MIN * 60,
        )

    @staticmethod
    def _otp_http_exception(exc: OTPError) -> HTTPException:
        if isinstance(exc, OTPExpired):
            return HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=String.TIME_LIMET_EXPAIRE)
        
        if isinstance(exc, OTPInvalid):
            return HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=String.INVALID_OTP)
        
        if isinstance(exc, OTPLocked):
            return HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Please wait {exc.retry_after} seconds before trying again",
            )
        
        if isinstance(exc, OTPBlocked):
            return HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Maximum OTP attempts exceeded; retry in {exc.retry_after} seconds",
            )
        
        if isinstance(exc, OTPResendCooldown):
            return HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Please wait {exc.retry_after} seconds before requesting another OTP",
            )
        
        return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="OTP request failed")

    async def login(
        self,
        payload: LoginRequest
    ) -> GlobalResponse:
        """
        1. Verify user credentials (email/phone and password)
        2. Send OTP. Verification are also required for all login attempta.

        """
        try:
            require_login_enabled(self.db)
            email_address = payload.email_address
            phone_number = payload.phone_number
            country_code = payload.country_code
            user_password: str = payload.user_password

            user_agent: str = self.request.headers.get("User-Agent")
            device_uuid: str = self.request.headers.get("X-Device-UUID")
            device_name: str = self.request.headers.get("X-Device-Name")
            device_type: str = self.request.headers.get("X-Device-Type")
            platform: str = self.request.headers.get("X-Platform")

            user: AccountTable = self.check_user_already_exists(
                email_address=email_address,
                phone_number=phone_number,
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
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail=String.INVALID_PASSWORD
                )

            if not user.email_address:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Email address is required for login verification"
                )

            otp: str = Generators.generate_otp()
            nonce = uuid.uuid4().hex
            tokenService = TokenService()
            # print(otp)

            otp_token = tokenService.create_otp_verification_token(
                challenge_id=nonce,
                account_id=user.account_id,
                purpose=OTPPurpose.LOGIN.value,
                channel=OTPMethod.EMAIL.value
            )

            await self.otp_manager.store_otp(
                account_id=user.account_id,
                purpose=OTPPurpose.LOGIN.value,
                code=otp,
            )

            # Send the email OTP in the background.
            user_profile: UserProfileTable = user.user_profile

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
                        "expires_in": 5
                    },
                    notification_type=NotificationType.ALERT,
                    send_email=True,
                )
            )
            self.db.commit()

            app_logger.info("Login verification requested: account_id=%s", user.account_id)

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
                    "resend-otp": {
                        "api": "auth/login/resend-otp",
                        "methode": "POST",
                        "payload": {
                            "otp_token": "str"
                        }
                    },
                    "verification": {
                        "api": "auth/login-verification",
                        "methode": "POST",
                        "payload": {
                            "otp_token": "str",
                            "email_address": "email_address",
                            "otp": "otp"
                        }
                    }
                }
            )

        except HTTPException:
            raise

        except OTPError as exc:
            raise self._otp_http_exception(exc) from exc

        except Exception as e:
            self.db.rollback()
            app_logger.exception("Login request failed")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=String.SERVER_ERROR
            )

    async def login_verification(
        self,
        payload: LoginVerificationRequest
    ) -> GlobalResponse:
        try:
            require_login_enabled(self.db)
            user_agent: str = self.request.headers.get("User-Agent")
            device_uuid: str = self.request.headers.get("X-Device-UUID")
            device_name: str = self.request.headers.get("X-Device-Name")
            device_type: str = self.request.headers.get("X-Device-Type")
            platform: str = self.request.headers.get("X-Platform")

            tokenService = TokenService()

            token_data: dict = tokenService.decode_token(payload.otp_token)

            if not token_data or token_data.get("type") != "otp_verification":
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid or expired OTP token"
                )

            if token_data.get("purpose") != OTPPurpose.LOGIN.value:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid OTP purpose"
                )

            if token_data.get("channel") != OTPMethod.EMAIL.value:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Login OTP must be verified by email"
                )

            account_id: str = token_data.get("sub")

            user: AccountTable = self.db.query(AccountTable).filter(
                AccountTable.account_id == account_id
            ).first()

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

            await self.otp_manager.verify(
                account_id=user.account_id,
                purpose=OTPPurpose.LOGIN.value,
                code=payload.otp,
            )

            ip_address = self.request.client.host if self.request.client else None
            session_id = Generators.generate_session_id()
            token_id = Generators.generate_token_id()

            access_token: str = tokenService.create_access_token(
                account_id=account_id,
                token_id=token_id,
                session_id=session_id
            )
            refresh_token: str = tokenService.create_refresh_token(
                token_id=token_id,
                account_id=account_id,
                session_id=session_id,
                device_uuid=device_uuid
            )

            # Logout other session
            sessions: List[SessionTable] = user.sessions
            session: SessionTable

            for session in sessions:
                session.is_login = False
                session.fcm_token = None
                session.logout_at = TimezoneHelpers.utcnow()

            self.db.commit()

            # Create new session
            session = SessionTable(
                session_id=session_id,
                account_id=user.account_id,
                fcm_token=None,
                device_uuid=device_uuid,
                device_name=device_name,
                device_type=device_type,
                platform=platform,
                last_ip_address=ip_address,
                is_login=True,
                otp_verified=True
            )
            self.db.add(session)

            NotificationServices(
                db=self.db,
                background_tasks=self.background_tasks,
            ).send_notification(
                NotificationData(
                    account_id=user.account_id,
                    email_address=user.email_address,
                    notification_event=NotificationEvent.NEW_LOGIN_DETECTED,
                    template_context={
                        "name": user.user_profile.full_name if user.user_profile else "PocketPay user",
                        "ip_address": ip_address,
                        "device_name": device_name or device_type or platform or "Unknown device",
                    },
                    notification_type=NotificationType.ALERT,
                    send_email=True,
                    send_push=True,
                )
            )
            self.db.commit()

            app_logger.info("Login OTP verified and session created: account_id=%s", user.account_id)

            return GlobalResponse(
                success=True,
                message="OTP verified successfully",
                data={
                    "account_id": user.account_id,
                    "access_token": access_token,
                    "refresh_token": refresh_token,
                    "token_type": "bearer",
                    "expires_in": ENV.JWT_ACCESS_EXPIRE_MIN,
                    "email_address": user.email_address,
                    "phone_number": f"{user.country_code or ''}{user.phone_number or ''}",
                }
            )

        except HTTPException:
            raise

        except OTPError as exc:
            raise self._otp_http_exception(exc) from exc

        except Exception:
            self.db.rollback()
            app_logger.exception("Login OTP verification failed")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=String.SERVER_ERROR
            )

    async def resend_login_otp(self, payload: LoginOTPResendRequest) -> GlobalResponse:
        try:
            require_login_enabled(self.db)
            token_service = TokenService()
            token_data = token_service.decode_token(payload.otp_token)

            if not token_data or token_data.get("type") != "otp_verification":
                raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired OTP token")
            
            if token_data.get("purpose") != OTPPurpose.LOGIN.value:
                raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid OTP purpose")
            
            if token_data.get("channel") != OTPMethod.EMAIL.value:
                raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Login OTP must be sent by email")

            user: AccountTable = self.db.query(AccountTable).filter(
                AccountTable.account_id == token_data.get("sub")
            ).first()

            if not user:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=String.USER_NOT_FOUND)
            
            if not user.settings:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=String.SETTINGS_NOT_FOUND)
            
            if user.settings.account_locked:
                raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=String.ACCOUNT_LOCKED)
            
            if not user.email_address:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email address is required for login verification")

            otp: str = Generators.generate_otp()
            await self.otp_manager.store_otp(
                account_id=user.account_id,
                purpose=OTPPurpose.LOGIN.value,
                code=otp,
            )
            profile: UserProfileTable = user.user_profile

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
                        "expires_in": 5
                    },
                    notification_type=NotificationType.ALERT,
                    send_email=True,
                )
            )
            self.db.commit()

            app_logger.info("Login verification code resent: account_id=%s", user.account_id)

            return GlobalResponse(
                success=True,
                message="A new login verification code has been sent to your email.",
                data={
                    "email_address": user.email_address, 
                    "purpose": OTPPurpose.LOGIN.value, 
                    "method": OTPMethod.EMAIL.value
                },
            )

        except HTTPException:
            raise

        except OTPError as exc:
            raise self._otp_http_exception(exc) from exc

        except Exception:
            self.db.rollback()
            app_logger.exception("Login verification code resend failed")
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=String.SERVER_ERROR)


class LoginServicesAdmin():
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

    def admin_login(
        self,
        payload: AdminLoginRequest
    ) -> GlobalResponse:
        try:
            authorization: str = self.request.headers.get("Authorization")
            user_agent: str = self.request.headers.get("User-Agent")
            device_uuid: str = self.request.headers.get("X-Device-UUID")
            device_name: str = self.request.headers.get("X-Device-Name")
            device_type: str = self.request.headers.get("X-Device-Type")
            platform: str = self.request.headers.get("X-Platform")
            email_address: str = str(payload.email_address).strip().lower()
            admin_password = payload.admin_password

            # Request info
            ip = self.request.client.host

            # Find admin
            admin: AdminTable = self.db.query(AdminTable).filter(
                func.lower(AdminTable.email_address) == email_address
            ).first()

            if not admin:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Admin not found"
                )

            if not admin.is_active:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN, 
                    detail="Admin account is inactive"
                )
            
            # Verify password
            if not Hashing.verify_password(admin_password, admin.password_hash):
                raise HTTPException(status_code=401, detail="Invalid password")

            # Get permissions based on role
            permissions = ROLE_PERMISSIONS.get(AdminRole(admin.role), [])

            session_id = Generators.generate_session_id

            # Current SQLite schema keeps one admin session row per admin_id.
            # Reuse it on repeated login instead of inserting a duplicate admin_id.
            session: SessionTable = self.db.query(SessionTable).filter(
                SessionTable.admin_id == admin.admin_id,
                SessionTable.device_uuid == device_uuid,
                SessionTable.device_name == device_name,
                SessionTable.device_type == device_type,
                SessionTable.platform == platform,
            ).first()
            
            if session:
                session.session_id = session_id
                session.device_uuid = device_uuid
                session.last_ip_address = ip
                session.is_login = True
                session.login_at = TimezoneHelpers.utcnow()
                session.logout_at = None
            else:
                session = SessionTable(
                    session_id=session_id,
                    admin_id=admin.admin_id,
                    device_uuid=device_uuid,
                    device_name=device_name,
                    device_type=device_type,
                    platform=platform,
                    last_ip_address=ip,
                    otp_verified=True,
                    is_login=True,
                )
                self.db.add(session)

            self.db.commit()
            self.db.refresh(session)

            # Generate tokens
            tokenService = TokenService()

            access_token = tokenService.create_access_token(
                account_id=admin.admin_id,
                token_id=session.session_id,
                session_id=session.session_id,
            )
        
            refresh_token = tokenService.create_refresh_token(
                token_id=session.session_id,
                account_id=admin.admin_id,
                session_id=session.session_id,
                device_uuid=device_uuid
            )
                        
            # Update last login
            admin.last_login_at = TimezoneHelpers.utcnow()
            admin.last_ip_address = ip
            self.db.commit()
            app_logger.info("Admin login succeeded: admin_id=%s", admin.admin_id)
            
            response = JSONResponse(
                content={
                    "success": True,
                    "message": "Login successful",
                    "data": {
                        "admin_id": admin.admin_id,
                        "access_token": access_token,
                        "refresh_token": refresh_token
                    }
                }
            )

            response.set_cookie(
                key="admin_access_token",
                value=access_token,
                httponly=False,
                secure=False,
                samesite="lax",
                max_age=60*60*24 * ENV.JWT_ACCESS_EXPIRE_MIN
            )
            response.set_cookie(
                key="admin_refresh_token",
                value=refresh_token,
                httponly=False,
                secure=False,
                samesite="lax",
                max_age=60*60*24 * ENV.JWT_REFRESH_EXPIRE_DAY
            )

            return response

        except HTTPException:
            raise
        
        except Exception as e:
            app_logger.exception("Admin login failed")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=String.SERVER_ERROR
            )

    