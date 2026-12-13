from starlette.middleware.base import BaseHTTPMiddleware

from app.core.database import SessionLocal
from app.models import AccountTable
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
            request.method == "OPTIONS"
            or self._is_public_path(request.url.path)
            or not self._is_protected_path(request.url.path)
        ):
            return await call_next(request)
        
        db = SessionLocal()

        userVerificationService = UserVerificationService(
            db=db,
            request=request
        )
        
        user: AccountTable = userVerificationService.verify_authorization()            

        request.state.user = user

        # db.close()

        return await call_next(request)

    def _is_protected_path(self, path: str) -> bool:
        return any(path == prefix or path.startswith(f"{prefix}/") for prefix in self.protected_prefixes)

    def _is_public_path(self, path: str) -> bool:
        return path in self.public_paths

    
