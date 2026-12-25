
from datetime import timedelta

from fastapi import BackgroundTasks, HTTPException, Request, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from typing import List

from app.core.logger import app_logger
from app.core.redis.redis_manager import redis_manager

from app.constants import String, ENV
from app.enums import NotificationType, OTPMethod, OTPPurpose
from app.models import DeletedUserTable, SessionTable, SettingsTable, BackupTwoFactorTable, AccountTable, CountryTable
from app.schema import (
    GlobalResponse, CancelDeleteAccountRequest, DeleteAccountRequest, LoginRequest,
    FCMTokenRequest, AccessTokenRequest, SessionUserResponse, ChangeEmailRequest,
    ChangePhoneRequest
)
from app.utils import Hashing, Generators, TimezoneHelpers, Validator
from app.integrations.email import email_manager
from app.templates.emails import AuthenticationEmail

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
            app_logger.debug("User sessions retrieved: account_id=%s count=%s", user.account_id, len(user.sessions))
            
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

        except Exception:
            app_logger.exception("Failed to retrieve user sessions")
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
            app_logger.info("User session revoked: account_id=%s session_id=%s", user.account_id, session_id)
            return GlobalResponse(success=True, message=String.LOGOUT_SUCCESSFUL, data={})
        
        except HTTPException:
            raise

        except Exception:
            self.db.rollback()
            app_logger.exception("Failed to revoke user session")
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
            app_logger.info("Other user sessions revoked: account_id=%s count=%s", user.account_id, len(sessions))
            return GlobalResponse(success=True, message="All other sessions logged out successfully", data={})
        
        except HTTPException:
            raise

        except Exception:
            self.db.rollback()
            app_logger.exception("Failed to revoke other user sessions")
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
            app_logger.info("All user sessions revoked: account_id=%s count=%s", user.account_id, len(sessions))
            return GlobalResponse(success=True, message="All sessions logged out successfully", data={})
        
        except HTTPException:
            raise

        except Exception:
            self.db.rollback()
            app_logger.exception("Failed to revoke all user sessions")
            raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=String.SERVER_ERROR)
    
