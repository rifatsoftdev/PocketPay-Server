# PocketPay-Server/app/middleware/user_auth_middleware.py

from fastapi import HTTPException, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.db.database import SessionLocal
from app.constants import AnsiColor, String
from app.models import AccountTable, SessionTable
from app.services.auth.user_verification import UserVerificationService



class UserAuthMiddleware(BaseHTTPMiddleware):
    def __init__(
        self,
        app,
        protected_prefixes: list[str] | None = None,
        public_paths: list[str] | None = None
    ):
        super().__init__(app)
        self.protected_prefixes = protected_prefixes or []
        self.public_paths = public_paths or []

    async def dispatch(self, request, call_next):
        if (
            request.method == "OPTIONS" or
            self._is_public_path(request.url.path) or
            not self._is_protected_path(request.url.path)
        ):
            return await call_next(request)

        db = SessionLocal()
        try:
            user: AccountTable
            session: SessionTable

            user, session = UserVerificationService(
                db=db,
                request=request
            ).verify_authorization()

            request.state.user = user
            request.state.session = session

            return await call_next(request)

        except HTTPException as exc:
            return JSONResponse(
                status_code=exc.status_code,
                content={"detail": exc.detail},
                headers=exc.headers,
            )
        
        except Exception as exc:
            print(f"{AnsiColor.RED}INFO{AnsiColor.RESET}:     {exc}")
            return JSONResponse(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                content={"detail": String.SERVER_ERROR},
            )
        
        finally:
            pass
            db.close()

    def _is_protected_path(self, path: str) -> bool:
        return any(path == prefix or path.startswith(f"{prefix}/") for prefix in self.protected_prefixes)

    def _is_public_path(self, path: str) -> bool:
        return any(
            path == public_path
            or (public_path.endswith("/") and path.startswith(public_path))
            for public_path in self.public_paths
        )

    
