from starlette.middleware.base import BaseHTTPMiddleware

from app.core.database import SessionLocal
from app.models import AccountTable
from app.services.auth.admin_verification import AdminVerificationService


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

        try:
            db = SessionLocal()

            adminVerificationService = AdminVerificationService(
                db=db,
                request=request
            )
            
            admin: AccountTable = adminVerificationService.verify_authorization()            

            request.state.admin = admin
            # db.close()

        except:
            pass

        return await call_next(request)

    def _is_protected_path(self, path: str) -> bool:
        return any(path == prefix or path.startswith(f"{prefix}/") for prefix in self.protected_prefixes)

    def _is_public_path(self, path: str) -> bool:
        return path in self.public_paths

    
