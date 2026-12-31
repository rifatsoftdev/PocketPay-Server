from fastapi import HTTPException, Request, BackgroundTasks, status
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from datetime import datetime, timedelta, timezone

from app.core.logger import app_logger

from app.constants import String
from app.enums import NotificationType
from app.schema import ForgetPasswordRequest, GlobalResponse, ResetPasswordRequest, ChangePasswordRequest
from app.models import AccountTable, ResetPasswordTable, SessionTable

from app.services.auth.token_service import TokenService
from app.utils import Hashing, Generators

from app.services.auth.user_repository import UserRepository
from app.services.auth.auth_settings import require_password_reset_enabled

from app.services.notification.notification_services import NotificationServices, NotificationData, NotificationEvent


templates = Jinja2Templates(directory="templates")


class PasswordService(UserRepository):
    def __init__(
        self,
        db: Session,
        background_tasks: BackgroundTasks,
        request: Request,
    ):
        self.db = db
        self.background_tasks = background_tasks
        self.request = request
        super().__init__(db)

    def forget_password(self, payload: ForgetPasswordRequest):
        try:
            require_password_reset_enabled(self.db)
            device_uuid: str = self.request.headers.get("X-Device-UUID")
            device_name: str = self.request.headers.get("X-Device-Name")
            device_type: str = self.request.headers.get("X-Device-Type")
            platform: str = self.request.headers.get("X-Platform")
            email_address: str = payload.email_address

            if not email_address:
                raise HTTPException(status_code=400, detail="Email address is required")

            # find user
            user: AccountTable = self.check_user_already_exists(
                phone_number=payload.phone_number,
                country_code=payload.country_code,
                email_address=payload.email_address
            )

            if not user:
                raise HTTPException(status_code=404, detail=String.USER_NOT_FOUND)

            # generate token
            tokenService = TokenService()

            otp_token: str = tokenService.create_password_reset_token(
                token_id=Generators.generate_token_id(),
                account_id=user.account_id
            )

            # check old password reset
            rst_password = self.db.query(ResetPasswordTable).filter(
                ResetPasswordTable.account_id == user.account_id,
                ResetPasswordTable.expires_at > datetime.now(timezone.utc),
                ResetPasswordTable.is_used == False
            ).first()

            if rst_password:
                raise HTTPException(status_code=409, detail=String.PASSWORD_RESET_ALREADY_SENT)
            
            else:
                rst_password = ResetPasswordTable(
                    account_id=user.account_id,
                    password_token=otp_token,
                    device_uuid=device_uuid,
                    device_name=device_name,
                    device_type=device_type,
                    platform=platform,
                    is_used=False,
                    expires_at=datetime.now(timezone.utc) + timedelta(minutes=15)
                )
                self.db.add(rst_password)
                self.db.flush()
            
            # Send the reset link by email. Keep the reset token out of push data.
            NotificationServices(
                db=self.db,
                background_tasks=self.background_tasks,
            ).send_notification(
                NotificationData(
                    account_id=user.account_id,
                    email_address=user.email_address,
                    notification_event=NotificationEvent.PASSWORD_RESET,
                    template_context={
                        "name": user.user_profile.full_name if user.user_profile else "PocketPay user",
                        "reset_url": f"{str(self.request.base_url).rstrip('/')}/auth/forget-password/{otp_token}",
                    },
                    send_email=True,
                )
            )

            NotificationServices(
                db=self.db,
                background_tasks=self.background_tasks,
            ).send_notification(
                NotificationData(
                    account_id=user.account_id,
                    title="Password reset requested",
                    body="A password reset was requested for your PocketPay account. Check your email to continue. If this was not you, secure your account.",
                    notification_type=NotificationType.ALERT,
                    send_push=True,
                )
            )

            # db commit and refresh
            self.db.commit()
            self.db.refresh(rst_password)
            app_logger.info("Password reset requested: account_id=%s", user.account_id)

            return GlobalResponse(
                success=True,
                message="Password reset link sent successfully",
                data={}
            )

        except HTTPException:
            raise

        except Exception as e:
            self.db.rollback()
            app_logger.exception("Password reset request failed")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=String.SERVER_ERROR
            )

    def reset_password_page(self, password_token: str):
        try:
            require_password_reset_enabled(self.db)
            tokenService = TokenService()
            payload: dict = tokenService.decode_token(password_token)

            if not payload or payload.get("type") != "password_reset":
                return templates.TemplateResponse(
                    request=self.request,
                    name="expired.html",
                    context={},
                )

            user = self.db.query(AccountTable).filter(
                AccountTable.account_id == (payload.get("sub") or payload.get("user_id"))
            ).first()
            
            if not user:
                return templates.TemplateResponse(
                    request=self.request,
                    name="expired.html",
                    context={},
                )

            rst_password = self.db.query(ResetPasswordTable).filter(
                ResetPasswordTable.account_id == user.account_id,
                ResetPasswordTable.password_token == password_token,
                ResetPasswordTable.is_used == False,
                ResetPasswordTable.expires_at > datetime.now(timezone.utc)
            ).first()

            if not rst_password:
                return templates.TemplateResponse(
                    request=self.request,
                    name="expired.html",
                    context={},
                )

            return templates.TemplateResponse(
                request=self.request,
                name="reset_password.html",
                context={"password_token": password_token},
            )

        except HTTPException:
            raise

        except Exception as e:
            app_logger.exception("Password reset page handling failed")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=String.SERVER_ERROR
            )

    def set_password(self, payload: ResetPasswordRequest):
        try:
            require_password_reset_enabled(self.db)
            reset_token = payload.password_token
            new_password = payload.new_password

            # Request info
            ip: str = self.request.client.host
            user_agent: str = self.request.headers.get("user-agent")
            auth: str = self.request.headers.get("authorization"),
            path: str = self.request.url.path,
            query: dict = dict(self.request.query_params),
            cookies: dict = self.request.cookies

            # check token
            tokenService = TokenService()
            payload: dict = tokenService.decode_token(reset_token)

            if not payload or payload.get("type") != "password_reset":
                raise HTTPException(status_code=400, detail=String.INVALID_OR_EXPIRED_TOKEN)

            user = self.db.query(AccountTable).filter(
                AccountTable.account_id == (payload.get("sub") or payload.get("user_id"))
            ).first()

            if not user:
                raise HTTPException(status_code=404, detail=String.USER_NOT_FOUND)

            # check old password reset
            rst_password = self.db.query(ResetPasswordTable).filter(
                ResetPasswordTable.account_id == user.account_id,
                ResetPasswordTable.password_token == reset_token,
                ResetPasswordTable.is_used == False
            ).first()

            if not rst_password:
                raise HTTPException(status_code=404, detail=String.PASSWORD_RESET_NOT_FOUND)

            # mark as used
            rst_password.is_used = True

            # update password
            user.password_hash = Hashing.create_hash(new_password)

            # Revoke every active user session after a password reset.
            active_sessions = self.db.query(SessionTable).filter(
                SessionTable.account_id == user.account_id,
                SessionTable.is_login.is_(True),
            ).all()
            logout_at = datetime.now(timezone.utc)
            for session in active_sessions:
                session.is_login = False
                session.fcm_token = None
                session.logout_at = logout_at

            # user Notification
            notificationServices = NotificationServices(
                db=self.db,
                background_tasks=self.background_tasks
            )

            notificationServices.send_notification(
                NotificationData(
                    account_id=user.account_id,
                    email_address=user.email_address,
                    notification_event=NotificationEvent.PASSWORD_CHANGE,
                    template_context={
                        "name": user.user_profile.full_name if user.user_profile else "PocketPay user",
                        "ip": ip,
                    },
                    notification_type=NotificationType.ALERT,
                    send_email=True,
                    send_push=True,
                )
            )
            self.db.commit()
           
            self.db.refresh(user)
            self.db.refresh(rst_password)
            app_logger.info("Password reset completed: account_id=%s", user.account_id)

            return GlobalResponse(
                success=True,
                message="Password reset successful. Please sign in again on your devices.",
                data={}
            )

        except HTTPException:
            raise

        except Exception as e:
            self.db.rollback()
            app_logger.exception("Password reset failed")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=String.SERVER_ERROR
            )

    def change_password(self, payload: ChangePasswordRequest):
        try:
            user_agent: str = self.request.headers.get("User-Agent")
            device_uuid: str = self.request.headers.get("X-Device-UUID")
            device_name: str = self.request.headers.get("X-Device-Name")
            device_type: str = self.request.headers.get("X-Device-Type")
            platform: str = self.request.headers.get("X-Platform")
            authenticated_user: AccountTable = self.request.state.user
            user: AccountTable = (
                self.db.query(AccountTable)
                .filter(AccountTable.account_id == authenticated_user.account_id)
                .first()
            )
            if user is None:
                raise HTTPException(status_code=404, detail="User not found")
            user_password: str = payload.user_password
            new_password: str = payload.new_password

            if user_password == new_password:
                raise HTTPException(status_code=400, detail="New password must be different")


            if not Hashing.verify_password(user_password, user.password_hash):
                raise HTTPException(status_code=401, detail=String.INVALID_PASSWORD)

            user.password_hash = Hashing.create_hash(new_password)

            ip: str = self.request.client.host

            # real time notification
            NotificationServices(
                db=self.db,
                background_tasks=self.background_tasks
            ).send_notification(
                notification_data=NotificationData(
                    user_id=user.account_id,
                    template="auth.password.changed",
                    context={
                        "ip": ip,
                    },
                    noty_type=NotificationType.ALERT,
                    push=True,
                    sms=False,
                    email=False
                )
            )

            self.db.commit()
            self.db.refresh(user)
            app_logger.info("Password changed: account_id=%s", user.account_id)

            return GlobalResponse(
                success=True,
                message="Password changed successfully",
                data={}
            )

        except HTTPException:
            raise

        except Exception as e:
            self.db.rollback()
            app_logger.exception("Password change failed")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=String.SERVER_ERROR
            )
    

