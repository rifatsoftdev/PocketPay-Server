# PocketPay-Server/app/middleware/admin_auth_middleware.py

from fastapi import HTTPException, status
from fastapi.responses import JSONResponse, RedirectResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.db.database import SessionLocal
from app.constants import AnsiColor, String, ENV
from app.models import AdminTable
from app.services.admin.admin_verification import AdminVerificationService



class AdminAuthMiddleware(BaseHTTPMiddleware):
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
            request.method == "OPTIONS"
            or self._is_public_path(request.url.path)
            or not self._is_protected_path(request.url.path)
        ):
            return await call_next(request)

        db = SessionLocal()
        try:
            admin: AdminTable = AdminVerificationService(
                db=db,
                request=request
            ).verify_authorization()

            request.state.admin = admin

            response = await call_next(request)
            refreshed_access_token = getattr(
                request.state,
                "refreshed_admin_access_token",
                None,
            )
            if refreshed_access_token:
                response.set_cookie(
                    key="admin_access_token",
                    value=refreshed_access_token,
                    httponly=False,
                    secure=False,
                    samesite="lax",
                    max_age=60 * ENV.JWT_ACCESS_EXPIRE_MIN,
                )

            return response

        except HTTPException as exc:
            if (
                request.method == "GET"
                and "text/html" in request.headers.get("Accept", "")
                and exc.status_code == status.HTTP_401_UNAUTHORIZED
            ):
                return RedirectResponse(url="/admin/login", status_code=303)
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
            db.close()

    def _is_protected_path(self, path: str) -> bool:
        return any(path == prefix or path.startswith(f"{prefix}/") for prefix in self.protected_prefixes)

    def _is_public_path(self, path: str) -> bool:
        return path in self.public_paths

    
