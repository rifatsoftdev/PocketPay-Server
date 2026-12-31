
from fastapi import HTTPException, status, Request, BackgroundTasks, Depends
from sqlalchemy.orm import Session
from typing import List

from app.core.db.database import get_db
from app.core.logger import app_logger
from app.constants import String

from app.utils import Hashing, TimezoneHelpers
from app.models import SessionTable, AdminTable
from app.models.admin_table import AdminRole, ROLE_PERMISSIONS

from app.services.auth.token_service import TokenService



class AdminVerificationService():
    def __init__(
        self,
        db: Session = None,
        background_tasks: BackgroundTasks = None,
        request: Request = None,
    ):
        self.db = db
        self.background_tasks = background_tasks
        self.request = request
        super().__init__()

    def get_current_admin(self, request: Request, db: Session) -> AdminTable:
        return AdminVerificationService(db=db, request=request).verify_authorization()

    def _get_role_permissions(self, admin: AdminTable) -> List[str]:
        return ROLE_PERMISSIONS.get(AdminRole(admin.role), [])

    def require_permission(self, required_permission: str):
        """
        Dependency factory to require a specific permission.
        
        Args:
            required_permission: The permission string required
            
        Returns:
            Dependency function that checks for the permission
        """
        async def permission_dependency(request: Request, db: Session = Depends(get_db)):
            current_admin = self.get_current_admin(request, db)
            if required_permission not in current_admin.role_permissions:
                app_logger.warning("Admin permission denied: admin_id=%s permission=%s", current_admin.admin_id, required_permission)
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Permission denied: {required_permission} required"
                )
            return current_admin
        
        return permission_dependency
    
    def require_any_permission(self, permissions: List[str]):
        """
        Dependency factory to require any of the specified permissions.
        
        Args:
            permissions: List of permission strings (any one is sufficient)
            
        Returns:
            Dependency function that checks for any permission
        """
        async def any_permission_dependency(request: Request, db: Session = Depends(get_db)):
            current_admin = self.get_current_admin(request, db)
            if not any(perm in current_admin.role_permissions for perm in permissions):
                app_logger.warning("Admin permission denied: admin_id=%s required_any=%s", current_admin.admin_id, permissions)
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Permission denied: one of {permissions} required"
                )
            return current_admin
        
        return any_permission_dependency
    
    def require_all_permissions(self, permissions: List[str]):
        """
        Dependency factory to require all of the specified permissions.
        
        Args:
            permissions: List of permission strings (all are required)
            
        Returns:
            Dependency function that checks for all permissions
        """
        async def all_permissions_dependency(request: Request, db: Session = Depends(get_db)):
            current_admin = self.get_current_admin(request, db)
            if not all(perm in current_admin.role_permissions for perm in permissions):
                app_logger.warning("Admin permission denied: admin_id=%s required_all=%s", current_admin.admin_id, permissions)
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Permission denied: all of {permissions} required"
                )
            return current_admin
        
        return all_permissions_dependency
    
    def require_role(self, required_role: AdminRole):
        """
        Dependency factory to require a specific role.
        
        Args:
            required_role: The AdminRole required
            
        Returns:
            Dependency function that checks for the role
        """
        async def role_dependency(request: Request, db: Session = Depends(get_db)):
            current_admin = self.get_current_admin(request, db)
            role_hierarchy = {
                AdminRole.VIEWER: 1,
                AdminRole.MODERATOR: 2,
                AdminRole.SUPER_ADMIN: 3
            }
            
            admin_role = AdminRole(current_admin.role)
            if role_hierarchy.get(admin_role, 0) < role_hierarchy.get(required_role, 0):
                app_logger.warning("Admin role denied: admin_id=%s required_role=%s", current_admin.admin_id, required_role.value)
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Role denied: {required_role.value} or higher required"
                )
            return current_admin
        
        return role_dependency
    
    def require_super_admin(self):
        """
        Dependency factory to require super_admin role.
        
        Returns:
            Dependency function that checks for super_admin role
        """
        return self.require_role(AdminRole.SUPER_ADMIN)
    
    def require_moderator_or_higher(self):
        """
        Dependency factory to require moderator or super_admin role.
        
        Returns:
            Dependency function that checks for moderator+ role
        """
        async def moderator_dependency(request: Request, db: Session = Depends(get_db)):
            current_admin = self.get_current_admin(request, db)
            admin_role = AdminRole(current_admin.role)
            if admin_role not in [AdminRole.MODERATOR, AdminRole.SUPER_ADMIN]:
                app_logger.warning("Admin role denied: admin_id=%s required_role=moderator_or_higher", current_admin.admin_id)
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Moderator or super admin role required"
                )
            return current_admin
        
        return moderator_dependency
    
    def verify_authorization(
        self,
        advance_check: bool = False,
        admin_password: str = None
    ) -> AdminTable:
        try:
            device_uuid = self.request.headers.get("X-Device-UUID")
            device_name = self.request.headers.get("X-Device-Name")
            device_type = self.request.headers.get("X-Device-Type")
            platform = self.request.headers.get("X-Platform")
            has_device_headers = all((device_uuid, device_name, device_type, platform))

            is_html_navigation = (
                self.request.method == "GET"
                and "text/html" in self.request.headers.get("Accept", "")
            )

            if not has_device_headers and not is_html_navigation:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="X-Device-UUID, X-Device-Name, X-Device-Type and X-Platform headers are required",
                )

            authorization = self.request.headers.get("Authorization", "")

            bearer_token = (
                authorization[7:].strip()
                if authorization.lower().startswith("bearer ")
                else None
            )

            access_token = bearer_token or self.request.cookies.get("admin_access_token")
            refresh_token = self.request.cookies.get("admin_refresh_token")
            token_service = TokenService()
            
            payload = token_service.decode_token(
                access_token,
                audience="pocketpay-api",
                issuer="pocketpay.dting.online",
            ) if access_token else None

            if not payload or payload.get("type") != "access":
                refresh_payload = token_service.decode_token(refresh_token) if refresh_token else None
                if not refresh_payload or refresh_payload.get("type") != "refresh":
                    raise HTTPException(
                        status_code=status.HTTP_401_UNAUTHORIZED,
                        detail="Access token is missing or expired and refresh token is invalid or expired",
                    )
                payload = refresh_payload

            admin_id = payload.get("sub")
            if not admin_id:
                raise HTTPException(status_code=401, detail=String.INVALID_TOKEN)

            admin = self.db.query(AdminTable).filter(AdminTable.admin_id == admin_id).first()
            
            if not admin:
                raise HTTPException(status_code=404, detail=String.ADMIN_NOT_FOUND)
            
            if not admin.is_active:
                raise HTTPException(status_code=403, detail="Admin account is inactive")

            session_query = self.db.query(SessionTable).filter(
                SessionTable.admin_id == admin.admin_id,
                SessionTable.is_login.is_(True),
            )

            token_session_id = payload.get("sid")
            token_device_uuid = payload.get("device_uuid")

            if token_session_id:
                session_query = session_query.filter(SessionTable.session_id == token_session_id)
            if device_uuid:
                session_query = session_query.filter(SessionTable.device_uuid == device_uuid)
            elif token_device_uuid:
                session_query = session_query.filter(
                    SessionTable.device_uuid == token_device_uuid
                )
            else:
                session_query = session_query.order_by(SessionTable.login_at.desc())

            session = session_query.first()
            if not session:
                raise HTTPException(status_code=401, detail=String.SESSION_NOT_FOUND)

            if token_device_uuid and token_device_uuid != session.device_uuid:
                raise HTTPException(status_code=401, detail=String.INVALID_TOKEN)

            if advance_check:
                if not admin_password:
                    raise HTTPException(status_code=400, detail="Admin password is required")
                if not Hashing.verify_password(admin_password, admin.password_hash):
                    raise HTTPException(status_code=401, detail=String.INVALID_PASSWORD)

            if payload.get("type") == "refresh":
                self.request.state.refreshed_admin_access_token = token_service.create_access_token(
                    account_id=admin.admin_id,
                    token_id=session.session_id,
                    session_id=session.session_id,
                )

            admin.role_permissions = self._get_role_permissions(admin)
            admin.token_payload = payload
            app_logger.debug("Admin authorization succeeded: admin_id=%s", admin.admin_id)
            
            return admin

        except HTTPException as exc:
            app_logger.warning(
                "Admin authorization rejected: status=%s detail=%s",
                exc.status_code,
                exc.detail,
            )
            raise
        except Exception as exc:
            app_logger.exception("Unexpected admin authorization failure")
            raise HTTPException(status_code=500, detail=String.SERVER_ERROR)

