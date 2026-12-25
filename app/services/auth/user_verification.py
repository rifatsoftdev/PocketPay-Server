from fastapi import HTTPException, status, Request, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List

from app.core.logger import app_logger

from app.constants import String
from app.utils import Hashing, TimezoneHelpers
from app.enums import KYCStatus
from app.models import SettingsTable, SessionTable, KYCTable, AccountTable

from app.services.auth.token_service import TokenService



class UserVerificationService():
    def __init__(
        self,
        db: Session = None,
        background_tasks: BackgroundTasks = None,
        request: Request = None,
    ):
        self.db = db
        self.background_tasks = background_tasks
        self.request = request
    
    # def verify_app_token(
    #     self,
    #     access_token: str,
    #     advanced: bool = False
    # ):
    #     payload = self._decode_token(access_token)

    #     if not payload:
    #         raise HTTPException(
    #             status_code=status.HTTP_401_UNAUTHORIZED,
    #             detail="Invalid App Token"
    #         )

    #     if (payload.get("type") != "app"):
    #         raise HTTPException(
    #             status_code=status.HTTP_401_UNAUTHORIZED,
    #             detail=String.INVALID_TOKEN_TYPE
    #         )

    #     # if payload.get("user_id") != user_id:
    #     #     raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=String.INVALID_TOKEN)
        
    #     return payload.get("app_id")

    def verify_authorization(
        self,
        advance_check: bool = False,
        user_password: str = None
    ) -> AccountTable:
        try:
            authorization: str = self.request.headers.get("Authorization")
            user_agent: str = self.request.headers.get("User-Agent")
            device_uuid: str = self.request.headers.get("X-Device-UUID")
            device_name: str = self.request.headers.get("X-Device-Name")
            device_type: str = self.request.headers.get("X-Device-Type")
            platform: str = self.request.headers.get("X-Platform")

            if (not device_uuid or not device_name or not device_type or not platform):
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="X-Device-UUID, X-Device-Name, X-Device-Type, X-Platform Required on headre."
                )

            if not authorization:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Missing Authorization header"
                )
            
            if not authorization.startswith("Bearer "):
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid token format"
                )

            access_token: str = authorization.split(" ")[1]
            tokenService = TokenService()
            payload: dict = tokenService.decode_token(access_token, "pocketpay-api", "pocketpay.dting.online")
            
            if not payload:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail=String.INVALID_TOKEN
                )

            if (payload.get("type") != "access"):
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail=String.INVALID_TOKEN_TYPE
                )
            
            user: AccountTable = self.db.query(AccountTable).filter(
                AccountTable.account_id == payload.get("sub")
            ).first()

            if not user:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=String.USER_NOT_FOUND
                )
            settings: SettingsTable = user.settings
            user_kyc: KYCTable = user.user_kyc
            sessions: List[SessionTable] = user.sessions

            if not settings:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=String.SETTINGS_NOT_FOUND
                )
            
            if (settings.account_locked):
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail=String.ACCOUNT_LOCKED
                )
            
            # verify password
            if advance_check and user_password:
                if not Hashing.verify_password(user_password, user.password_hash):
                    raise HTTPException(
                        status_code=status.HTTP_401_UNAUTHORIZED,
                        detail=String.INVALID_PASSWORD
                    )

            if (advance_check and (not user_kyc or user_kyc.kyc_status != KYCStatus.VERIFIED)):
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail=String.VERIFY_KYC_FIRST
                )
            
            # Get current session
            current_session: SessionTable = None
            session: SessionTable

            for session in sessions:
                if (session.device_uuid == device_uuid and
                    session.device_name == device_name and
                    session.device_type == device_type and
                    session.platform == platform):
                    current_session = session
                    break

            if not current_session:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail=String.SESSION_NOT_FOUND
                )
            
            # if not current_session.is_login:
            #     raise HTTPException(
            #         status_code=status.HTTP_401_UNAUTHORIZED,
            #         detail=String.USER_NOT_LOGIN
            #     )
            
            ip_address = self.request.client.host if self.request.client else None
            current_session.last_seen_at = TimezoneHelpers.utcnow()
            current_session.last_ip_address = ip_address
            app_logger.debug("User authorization succeeded: account_id=%s", user.account_id)
            
            return user

        except HTTPException as exc:
            app_logger.warning("User authorization rejected: status=%s", exc.status_code)
            raise

        except Exception:
            app_logger.exception("Unexpected user authorization failure")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=String.SERVER_ERROR
            )
   
    
