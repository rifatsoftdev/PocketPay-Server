
from fastapi import HTTPException, status, Request, BackgroundTasks, Depends
from sqlalchemy.orm import Session
from typing import List

from app.core.database import get_db
from app.constants import AnsiColor, String, ENV

from app.utils import Hashing, TimezoneHelpers
from app.models import SessionTable, AdminTable
from app.models.admin_table import AdminTable, AdminRole, ROLE_PERMISSIONS, AdminPermissions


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
            current_admin = await self.get_current_admin(request, db)
            admin_role = AdminRole(current_admin.role)
            if admin_role not in [AdminRole.MODERATOR, AdminRole.SUPER_ADMIN]:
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

            
            if not admin.is_active:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Admin account is inactive"
                )


           
            if advance_check and not Hashing.verify_password(admin_password, admin.password_hash):
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail=String.INVALID_PASSWORD
                )

            # fetch session
            session = self.db.query(SessionTable).filter(
                SessionTable.admin_id == admin.admin_id,
                SessionTable.device_uuid == device_uuid,
                SessionTable.device_type == device_type,
                SessionTable.device_name == device_name,
                SessionTable.platform == platform,
                SessionTable.is_login == True
            ).first()

            if not session:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail=String.SESSION_NOT_FOUND
                )
            
            if not session.is_login:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail=String.ADMIN_NOT_LOGIN
                )

            admin.role_permissions = self._get_role_permissions(admin)
            admin.token_payload = payload

            return admin

        except HTTPException:
            raise

        except Exception as e:
            print(f"{AnsiColor.RED}INFO{AnsiColor.RESET}:     {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=String.SERVER_ERROR
            )

