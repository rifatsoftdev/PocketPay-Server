
from fastapi import HTTPException, status, Request, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List

from app.constants import AnsiColor, String, ENV

from app.utils import Hashing, TimezoneHelpers
from app.enums import KYCStatus
from app.models import SettingsTable, SessionTable, AdminTable, KYCTable, AccountTable

from app.services.auth.token_service import TokenGenerators



class AdminVerificationService(TokenGenerators):
    def __init__(
        self,
        db: Session = None,
        background_tasks: BackgroundTasks = None,
        request: Request = None,
    ):
        self.db = db
        self.background_tasks = background_tasks
        self.request = request
        super().__init__(self.db)

    def verify_authorization(
        self,
        advance_check: bool = False,
        user_password: str = None
    ) -> AdminTable:
        try:
            authorization: str = self.request.headers.get("Authorization")
            user_agent: str = self.request.headers.get("User-Agent")
            device_uuid: str = self.request.headers.get("X-Device-UUID")
            device_name: str = self.request.headers.get("X-Device-Name")
            device_type: str = self.request.headers.get("X-Device-Type")
            platform: str = self.request.headers.get("X-Platform")


            # if not authorization:
            #     raise HTTPException(
            #         status_code=status.HTTP_401_UNAUTHORIZED,
            #         detail="Missing Authorization header"
            #     )

            # if not authorization.startswith("Bearer "):
            #     raise HTTPException(
            #         status_code=status.HTTP_401_UNAUTHORIZED,
            #         detail="Invalid token format"
            #     )

            access_token = self.request.cookies.get("admin_access_token")
            refresh_token = self.request.cookies.get("admin_refresh_token")

            payload: dict | None = self._decode_token(access_token) if access_token else None
            refreshed_access_token = None

            if not payload or payload.get("type") != "access":
                refresh_payload = self._decode_token(refresh_token) if refresh_token else None
                if not refresh_payload or refresh_payload.get("type") != "refresh":
                    raise HTTPException(
                        status_code=status.HTTP_401_UNAUTHORIZED,
                        detail="Access token expired or missing; refresh token is invalid or expired."
                    )

                admin_id = refresh_payload.get("admin_id")
                if not admin_id:
                    raise HTTPException(
                        status_code=status.HTTP_401_UNAUTHORIZED,
                        detail=String.INVALID_TOKEN
                    )

                admin: AdminTable = self.db.query(AdminTable).filter(
                    AdminTable.admin_id == admin_id
                ).first()
                if not admin:
                    raise HTTPException(
                        status_code=status.HTTP_404_NOT_FOUND,
                        detail=String.ADMIN_NOT_FOUND
                    )
                if not admin.is_active:
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="Admin account is inactive"
                    )

                refreshed_access_token = self._create_token(
                    data={key: value for key, value in refresh_payload.items() if key not in {"exp", "type"}},
                    token_type="access",
                    expire_min=ENV.ACCESS_EXPIRE_MIN,
                )
                self.request.state.refreshed_admin_access_token = refreshed_access_token
                return admin

            if payload.get("type") != "access":
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail=String.INVALID_TOKEN_TYPE
                )

            # fetch admin
            admin: AdminTable = self.db.query(AdminTable).filter(
                AdminTable.admin_id == payload.get("admin_id")
            ).first()

            if not admin:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=String.ADMIN_NOT_FOUND
                )

            # verify password
            # if not Hashing.verify_password(password, admin.password_hash):
            #     raise HTTPException(
            #         status_code=status.HTTP_401_UNAUTHORIZED,
            #         detail=String.INVALID_PASSWORD
            #     )

            # fetch session
            # session = db_session.query(AdminSessionTable).filter(
            #     AdminSessionTable.admin_id == user_id,
            #     AdminSessionTable.device_id == device_id,
            #     AdminSessionTable.device_uuid == device_uuid,
            #     AdminSessionTable.is_login == True
            # ).first()

            # if not session:
            #     raise HTTPException(
            #         status_code=status.HTTP_401_UNAUTHORIZED,
            #         detail=String.SESSION_NOT_FOUND
            #     )
            
            # if not session.is_login:
            #     raise HTTPException(
            #         status_code=status.HTTP_401_UNAUTHORIZED,
            #         detail=String.ADMIN_NOT_LOGIN
            #     )

            return admin

        except HTTPException:
            raise

        except Exception as e:
            print(f"{AnsiColor.RED}INFO{AnsiColor.RESET}:     {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=String.SERVER_ERROR
            )

