
from datetime import timedelta
import uuid

from fastapi import BackgroundTasks, HTTPException, Request, status
from sqlalchemy.orm import Session
from typing import List

from app.constants import AnsiColor, String, ENV
from app.enums import NotificationType, OTPMethod, OTPPurpose
from app.models import DeletedUserTable, SessionTable, SettingsTable, BackupTwoFactorTable, AccountTable
from app.schema import (
    GlobalResponse, CancelDeleteAccountRequest, DeleteAccountRequest, LoginRequest,
    FCMTokenRequest, AccessTokenRequest, SessionUserResponse
)
from app.utils import Hashing, Helpers, Generators, TimezoneHelpers
from app.integrations.email.smtp_email import SMTPEmail
from app.services.redis_manager import redis_manager

from app.services.auth.user_verification import UserVerificationService
from app.services.auth.otp_service import OTPService

from app.services.auth.user_repository import UserRepository
from app.services.auth.token_service import TokenService

from app.services.notification.noticication_services import NotificationServices, NotificationData


class SessionServices(OTPService, UserRepository):
    def __init__(
        self,
        db: Session,
        background_tasks: BackgroundTasks,
        request: Request,
    ):
        OTPService.__init__(
            self,
            db=db,
            background_tasks=background_tasks,
            request=request,
        )
        UserRepository.__init__(self, db)

    def all_session(self) -> GlobalResponse:
        try:
            user_agent: str = self.request.headers.get("User-Agent")
            device_uuid: str = self.request.headers.get("X-Device-UUID")
            device_name: str = self.request.headers.get("X-Device-Name")
            device_type: str = self.request.headers.get("X-Device-Type")
            platform: str = self.request.headers.get("X-Platform")
            user: AccountTable = self.request.state.user
            
            sessions = [
                SessionUserResponse.model_validate(session)
                for session in user.sessions
            ]
            
            return GlobalResponse(
                success=True,
                message="All transactions fetched successfully",
                data={
                    "session": sessions
                }
            )
        
        except HTTPException:
            raise

        except Exception as e:
            print(f"{AnsiColor.RED}INFO{AnsiColor.RESET}:     {e}")
            raise HTTPException(status_code=500, detail=String.SERVER_ERROR)

    def _current_session_id(self) -> str | None:
        authorization = self.request.headers.get("Authorization", "")
        scheme, _, token = authorization.partition(" ")
        if scheme.lower() != "bearer" or not token:
            return None

        payload = TokenService().decode_token(token)
        if not payload or payload.get("type") != "access":
            return None
        return payload.get("sid")

    @staticmethod
    def _revoke_sessions(sessions: List[SessionTable]) -> None:
        logout_at = TimezoneHelpers.utcnow()
        for session in sessions:
            session.is_login = False
            session.fcm_token = None
            session.logout_at = logout_at

    def logout_specific_session(self, session_id: str | None = None) -> GlobalResponse:
        try:
            user: AccountTable = self.request.state.user
            session_id = session_id or self.request.path_params.get("session_id") or self.request.query_params.get("session_id")
            if not session_id:
                raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Session ID is required")

            session = self.db.query(SessionTable).filter(
                SessionTable.account_id == user.account_id,
                SessionTable.session_id == session_id,
                SessionTable.is_login.is_(True),
            ).first()
            if not session:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=String.SESSION_NOT_FOUND)

            self._revoke_sessions([session])
            self.db.commit()
            return GlobalResponse(success=True, message=String.LOGOUT_SUCCESSFUL, data={})
        except HTTPException:
            raise
        except Exception as e:
            self.db.rollback()
            print(f"{AnsiColor.RED}INFO{AnsiColor.RESET}:     {e}")
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=String.SERVER_ERROR)

    def logout_all_other_sessions(self) -> GlobalResponse:
        try:
            user: AccountTable = self.request.state.user
            current_session_id = self._current_session_id()
            if not current_session_id:
                raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=String.USER_NOT_LOGIN)

            sessions = self.db.query(SessionTable).filter(
                SessionTable.account_id == user.account_id,
                SessionTable.is_login.is_(True),
                SessionTable.session_id != current_session_id,
            ).all()
            self._revoke_sessions(sessions)
            self.db.commit()
            return GlobalResponse(success=True, message="All other sessions logged out successfully", data={})
        
        except HTTPException:
            raise

        except Exception as e:
            self.db.rollback()
            print(f"{AnsiColor.RED}INFO{AnsiColor.RESET}:     {e}")
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=String.SERVER_ERROR)

    def logout_all_session(self) -> GlobalResponse:
        try:
            user: AccountTable = self.request.state.user
            sessions = self.db.query(SessionTable).filter(
                SessionTable.account_id == user.account_id,
                SessionTable.is_login.is_(True),
            ).all()
            self._revoke_sessions(sessions)
            self.db.commit()
            return GlobalResponse(success=True, message="All sessions logged out successfully", data={})
        except HTTPException:
            raise
        except Exception as e:
            self.db.rollback()
            print(f"{AnsiColor.RED}INFO{AnsiColor.RESET}:     {e}")
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=String.SERVER_ERROR)
    
    


class AccountServices(OTPService, UserRepository):
    def __init__(
        self,
        db: Session,
        background_tasks: BackgroundTasks,
        request: Request,
    ):
        OTPService.__init__(
            self,
            db=db,
            background_tasks=background_tasks,
            request=request,
        )
        UserRepository.__init__(self, db)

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

            return GlobalResponse(
                success=True,
                message="All sessions logged out successfully",
                data={}
            )

        except HTTPException:
            raise

        except Exception as e:
            print(f"{AnsiColor.RED}INFO{AnsiColor.RESET}:     {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=String.SERVER_ERROR
            )

    def refresh_access_token(self, payload: AccessTokenRequest) -> GlobalResponse:
        try:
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
            user: AccountTable = self.request.state.user
            fcm_token: str = payload.fcm_token
            
            
            # find db
            existing: SessionTable = self.db.query(SessionTable).filter(
                SessionTable.account_id == user.account_id,
                SessionTable.device_uuid == device_uuid,
                SessionTable.device_name == device_name,
                SessionTable.device_type == device_type,
                SessionTable.platform == platform,
            ).first()
            
            if (not existing):
                raise HTTPException(
                    status_code=404,
                    detail=String.SESSION_NOT_FOUND
                )
            
            existing.fcm_token = fcm_token
            self.db.commit()
            self.db.refresh(existing)
            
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
                user_id=user.account_id,
                full_name=user.full_name,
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
            settings = self.db.query(SettingsTable).filter(SettingsTable.user_id == user.user_id).first()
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
                data=NotificationData(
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
    #         print(f"{AnsiColor.RED}INFO{AnsiColor.RESET}:     {e}")
            # raise HTTPException(
            #         status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            #         detail=String.SERVER_ERROR
            #     )



