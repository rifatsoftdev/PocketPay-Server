from datetime import datetime, timezone, timedelta
from fastapi import BackgroundTasks, HTTPException, Request, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_, func, desc

from app.constants import AnsiColor, String, ENV
from app.enums import NotificationType
from app.models import DeletedUserTable, NotificationTable, SessionTable, SettingsTable, AdminTable, UserProfileTable
from app.schema import GlobalResponse, CancelDeleteAccountRequest
from app.utils import Helpers, Generators, Hashing

from app.models.admin_table import AdminTable, AdminRole, ROLE_PERMISSIONS, AdminPermissions

from app.models import AccountTable, WalletTable, KYCTable
from app.services.auth.user_verification import UserVerificationService
from app.schema.auth_schemas import DeleteAccountRequest
from app.services.auth.user_verification import UserVerificationService

from admin.schema.admin_schema import *
from app.services.auth.token_service import TokenGenerators

from app.core.logger_config import logger



class AdminManagementServices(UserVerificationService, TokenGenerators):
    def __init__(
        self,
        db: Session,
        background_tasks: BackgroundTasks,
        request: Request,
    ):
        UserVerificationService.__init__(
            self,
            db=db,
            background_tasks=background_tasks,
            request=request,
        )
        TokenGenerators.__init__(self, db)
    
    
    def admin_login(
        self,
        payload: AdminLoginRequest
    ) -> GlobalResponse:
        try:
            authorization: str = self.request.headers.get("Authorization")
            user_agent: str = self.request.headers.get("User-Agent")
            device_uuid: str = self.request.headers.get("X-Device-UUID")
            device_name: str = self.request.headers.get("X-Device-Name")
            device_type: str = self.request.headers.get("X-Device-Type")
            platform: str = self.request.headers.get("X-Platform")
            email_address: str = str(payload.email_address).strip().lower()
            admin_password = payload.admin_password

            # Request info
            ip = self.request.client.host

            # Find admin
            admin: AdminTable = self.db.query(AdminTable).filter(
                func.lower(AdminTable.email_address) == email_address
            ).first()

            if not admin:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Admin not found"
                )

            if not admin.is_active:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN, 
                    detail="Admin account is inactive"
                )
            
            # Verify password
            if not Hashing.verify_password(admin_password, admin.password_hash):
                raise HTTPException(status_code=401, detail="Invalid password")

            # Get permissions based on role
            permissions = ROLE_PERMISSIONS.get(AdminRole(admin.role), [])

            session_id = Generators.generate_id("session")
            now = datetime.now(timezone.utc)

            # Current SQLite schema keeps one admin session row per admin_id.
            # Reuse it on repeated login instead of inserting a duplicate admin_id.
            session = self.db.query(SessionTable).filter(
                SessionTable.admin_id == admin.admin_id,
                SessionTable.device_uuid == device_uuid,
                SessionTable.device_name == device_name,
                SessionTable.device_type == device_type,
                SessionTable.platform == platform,
            ).first()
            
            if session:
                session.session_id = session_id
                session.device_uuid = device_uuid
                session.last_ip_address = ip
                session.is_login = True
                session.login_at = now
                session.logout_at = None
            else:
                session = SessionTable(
                    session_id=session_id,
                    admin_id=admin.admin_id,
                    device_uuid=device_uuid,
                    device_name=device_name,
                    device_type=device_type,
                    platform=platform,
                    last_ip_address=ip,
                    otp_verified=True,
                    is_login=True,
                )
                self.db.add(session)

            self.db.commit()
            self.db.refresh(session)

            # Generate tokens
            access_token = self._create_token(
                token_type="access",
                expire_min=ENV.OTP_TOKEN_EXPIRE_MIN,
                data={
                    "admin_id": admin.admin_id,
                    "email_address": admin.email_address,
                    "role": admin.role,
                    "permissions": permissions,
                }
            )
        
            refresh_token = self._create_token(
                token_type="refresh",
                expire_min=ENV.REFRESH_EXPIRE_MIN,
                data={
                    "admin_id": admin.admin_id,
                    "email_address": admin.email_address,
                    "role": admin.role,
                    "permissions": permissions
                }
            )
                        
            # Update last login
            admin.last_login_at = datetime.now(timezone.utc)
            admin.last_ip_address = ip
            self.db.commit()
            
            response = JSONResponse(
                content={
                    "success": True,
                    "message": "Login successful",
                    "data": {
                        "admin_id": admin.admin_id,
                        "access_token": access_token,
                        "refresh_token": refresh_token
                    }
                }
            )

            response.set_cookie(
                key="admin_access_token",
                value=access_token,
                httponly=False,
                secure=False,
                samesite="lax",
                max_age=60 * ENV.ACCESS_EXPIRE_MIN
            )
            response.set_cookie(
                key="admin_refresh_token",
                value=refresh_token,
                httponly=False,
                secure=False,
                samesite="lax",
                max_age=60 * ENV.REFRESH_EXPIRE_MIN
            )

            return response

        except HTTPException:
            raise
        
        except Exception as e:
            print(f"{AnsiColor.RED}INFO{AnsiColor.RESET}: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=String.SERVER_ERROR
            )

    def admin_logout(
        self
    ) -> GlobalResponse:
        try:
            authorization: str = self.request.headers.get("Authorization")
            user_agent: str = self.request.headers.get("User-Agent")
            device_uuid: str = self.request.headers.get("X-Device-UUID")
            device_name: str = self.request.headers.get("X-Device-Name")
            device_type: str = self.request.headers.get("X-Device-Type")
            platform: str = self.request.headers.get("X-Platform")
            admin: AdminTable = self.request.state.admin


            session: SessionTable = self.db.query(SessionTable).filter(
                SessionTable.admin_id == admin.admin_id,
                SessionTable.device_uuid == device_uuid,
                SessionTable.device_name == device_name,
                SessionTable.device_type == device_type,
                SessionTable.platform == platform,
            ).first()

            if session:
                session.logout_at = datetime.now(timezone.utc)
                session.is_login = False
                self.db.commit()

            # 2️⃣ Response + cookie clear
            response = JSONResponse({
                "success": True,
                "message": "Logged out successfully"
            })

            response.delete_cookie("admin_access_token")
            response.delete_cookie("admin_refresh_token")

            return response
        
        except HTTPException:
            raise
        
        except Exception as e:
            print(f"{AnsiColor.RED}INFO{AnsiColor.RESET}: {e}")
            raise HTTPException(status_code=500, detail="Internal server error")
            
    def get_admin_profile(
        self
    ) -> GlobalResponse:
        try:
            authorization: str = self.request.headers.get("Authorization")
            user_agent: str = self.request.headers.get("User-Agent")
            device_uuid: str = self.request.headers.get("X-Device-UUID")
            device_name: str = self.request.headers.get("X-Device-Name")
            device_type: str = self.request.headers.get("X-Device-Type")
            platform: str = self.request.headers.get("X-Platform")
            admin: AdminTable = self.request.state.admin

            return GlobalResponse(
                success=True,
                message="Profile retrieved successfully",
                data={
                    "admin_id": admin.admin_id,
                    "email": admin.email_address,
                    "full_name": admin.full_name,
                    "role": admin.role,
                    "permissions": ROLE_PERMISSIONS.get(AdminRole(admin.role), []),
                    "is_active": admin.is_active,
                    "is_super_admin": admin.is_super_admin,
                    "profile_image_url": admin.profile_image_url,
                    "last_login_at": admin.last_login_at,
                    "created_at": admin.created_at
                }
            )

        except HTTPException:
            raise

        except Exception as e:
            print(f"{AnsiColor.RED}INFO{AnsiColor.RESET}:     {e}")
            raise HTTPException(status_code=500, detail="Internal server error")

    def refresh_admin_token(
        self,
        payload: AdminRefreshTokenRequest
    ) -> GlobalResponse:
        try:
            authorization: str = self.request.headers.get("Authorization")
            user_agent: str = self.request.headers.get("User-Agent")
            device_uuid: str = self.request.headers.get("X-Device-UUID")
            device_name: str = self.request.headers.get("X-Device-Name")
            device_type: str = self.request.headers.get("X-Device-Type")
            platform: str = self.request.headers.get("X-Platform")
            refresh_token = payload.refresh_token

            if not refresh_token:
                raise HTTPException(status_code=400, detail="Refresh token is required")

            # Decode the refresh token
            payload = self._decode_token(refresh_token)
            
            if not payload:
                raise HTTPException(status_code=401, detail="Invalid or expired refresh token")

            # Check token type
            if payload.get("type") != "refresh":
                raise HTTPException(status_code=401, detail="Invalid token type")

            admin_id = payload.get("admin_id")
            if not admin_id:
                raise HTTPException(status_code=401, detail="Invalid token payload")

            # Find admin
            admin = self.db.query(AdminTable).filter(AdminTable.admin_id == admin_id).first()
            if not admin:
                raise HTTPException(status_code=404, detail="Admin not found")

            if not admin.is_active:
                raise HTTPException(status_code=403, detail="Admin account is inactive")

            # Verify refresh token hash against session
            session = self.db.query(AdminSessionTable).filter(
                AdminSessionTable.admin_id == admin_id,
                AdminSessionTable.is_login == True
            ).first()

            if not session:
                raise HTTPException(status_code=401, detail="Session not found or expired")

            # Verify refresh token hash
            if not Hashing.verify_hash(refresh_token, session.refresh_token_hash):
                raise HTTPException(status_code=401, detail="Invalid refresh token")

            # Get permissions based on role
            permissions = ROLE_PERMISSIONS.get(AdminRole(admin.role), [])

            # Generate new tokens
            access_token = self._create_access_token(data={
                "admin_id": admin.admin_id,
                "email": admin.email,
                "role": admin.role,
                "permissions": permissions,
                "device_id": device_id or payload.get("device_id"),
                "device_uuid": device_uuid or payload.get("device_uuid")
            })

            new_refresh_token = self._create_refresh_token(data={
                "admin_id": admin.admin_id,
                "email": admin.email,
                "role": admin.role,
                "permissions": permissions,
                "device_id": device_id or payload.get("device_id"),
                "device_uuid": device_uuid or payload.get("device_uuid")
            })

            # Update session with new token hashes
            session.access_token_hash = Hashing.create_hash(access_token)
            session.refresh_token_hash = Hashing.create_hash(new_refresh_token)
            self.db.commit()

            response = JSONResponse(
                content={
                    "success": True,
                    "message": "Token refreshed successfully",
                    "data": {
                        "access_token": access_token,
                        "refresh_token": new_refresh_token
                    }
                }
            )

            response.set_cookie(
                key="admin_access_token",
                value=access_token,
                httponly=False,
                secure=False,
                samesite="lax",
                max_age=60 * ENV.ACCESS_EXPIRE
            )
            response.set_cookie(
                key="admin_refresh_token",
                value=new_refresh_token,
                httponly=False,
                secure=False,
                samesite="lax",
                max_age=60 * ENV.REFRESH_EXPIRE
            )

            return response

        except HTTPException:
            raise
        
        except Exception as e:
            print(f"{AnsiColor.RED}INFO{AnsiColor.RESET}: {e}")
            raise HTTPException(status_code=500, detail="Internal server error")

    def update_own_profile(
        self,
        payload: AdminSelfUpdateRequest,
    ) -> GlobalResponse:
        try:
            admin_id: str = self.verify_authorization(self.authorization)
            current_admin = self.db.query(AdminTable).filter(
                AdminTable.admin_id == admin_id
            ).first()

            if not current_admin:
                raise HTTPException(status_code=404, detail="Admin not found")
            
            if payload.email and payload.email != current_admin.email:
                existing_admin = self.db.query(AdminTable).filter(AdminTable.email == payload.email).first()
                if existing_admin:
                    raise HTTPException(status_code=409, detail="Admin with this email already exists")
                current_admin.email = payload.email

            if payload.full_name is not None:
                current_admin.full_name = payload.full_name
            if payload.profile_image_url is not None:
                current_admin.profile_image_url = payload.profile_image_url

            current_admin.updated_at = datetime.now(timezone.utc)
            self.db.commit()
            self.db.refresh(current_admin)

            return GlobalResponse(
                success=True,
                message="Profile updated successfully",
                data={
                    "admin_id": current_admin.admin_id,
                    "email": current_admin.email,
                    "full_name": current_admin.full_name,
                    "profile_image_url": current_admin.profile_image_url,
                    "role": current_admin.role,
                    "is_active": current_admin.is_active,
                    "is_super_admin": current_admin.is_super_admin,
                    "updated_at": current_admin.updated_at
                }
            )

        except HTTPException:
            raise

        except Exception as e:
            print(f"{AnsiColor.RED}INFO{AnsiColor.RESET}: {e}")
            raise HTTPException(status_code=500, detail="Internal server error")

    def create_admin(self, payload: AdminCreateRequest) -> GlobalResponse:
        try:
            # Check if email already exists
            existing_admin = self.db.query(AdminTable).filter(AdminTable.email == payload.email).first()
            if existing_admin:
                raise HTTPException(status_code=409, detail="Admin with this email already exists")
            
            # Create new admin
            admin_id = Generators.generate_user_id()  # Using same generator for admin IDs
            password_hash = Hashing.create_hash(payload.password)
            
            new_admin = AdminTable(
                admin_id=admin_id,
                email=payload.email,
                password_hash=password_hash,
                full_name=payload.full_name,
                profile_image_url=payload.profile_image_url,
                role=payload.role.value,
                is_active=True,
                is_super_admin=False
            )
            
            self.db.add(new_admin)
            self.db.commit()
            self.db.refresh(new_admin)
            
            # Request info
            ip = self.request.client.host
            
            # Log the creation
            new_notification = AdminSessionTable(
                admin_id=admin_id,
                session_id=f"created_by_{new_admin.admin_id}",
                device_uuid=None,
                device_id=None,
                last_ip_address=ip,
                login_at=datetime.now(timezone.utc),
                logout_at=datetime.now(timezone.utc),
                is_login=False
            )
            self.db.add(new_notification)
            self.db.commit()
            
            return GlobalResponse(
                success=True,
                message="Admin created successfully",
                data={
                    "admin_id": new_admin.admin_id,
                    "email": new_admin.email,
                    "full_name": new_admin.full_name,
                    "role": new_admin.role
                }
            )
            
        except HTTPException:
            raise
        
        except Exception as e:
            print(f"{AnsiColor.RED}INFO{AnsiColor.RESET}: {e}")
            raise HTTPException(status_code=500, detail="Internal server error")

    def list_admins(
        self,
        page: int,
        limit: int,
        role: Optional[AdminRole] = None,
        is_active: Optional[bool] = None,
        search: Optional[str] = None,
    ) -> GlobalResponse:
        try:
            query = self.db.query(AdminTable)
            
            # Apply filters
            if role:
                query = query.filter(AdminTable.role == role.value)
            if is_active is not None:
                query = query.filter(AdminTable.is_active == is_active)
            if search:
                query = query.filter(
                    or_(
                        AdminTable.email.ilike(f"%{search}%"),
                        AdminTable.full_name.ilike(f"%{search}%"),
                        AdminTable.admin_id.ilike(f"%{search}%")
                    )
                )
            
            # Get total count
            total = query.count()
            
            # Apply pagination
            offset = (page - 1) * limit
            admins = query.order_by(desc(AdminTable.created_at)).offset(offset).limit(limit).all()
            
            # Format response
            admin_list = []
            for admin in admins:
                admin_list.append({
                    "admin_id": admin.admin_id,
                    "email": admin.email,
                    "full_name": admin.full_name,
                    "role": admin.role,
                    "is_active": admin.is_active,
                    "is_super_admin": admin.is_super_admin,
                    "last_login_at": admin.last_login_at,
                    "created_at": admin.created_at
                })
            
            return GlobalResponse(
                success=True,
                message="Admins retrieved successfully",
                data={"admins": admin_list},
                pagination={
                    "page": page,
                    "limit": limit,
                    "total": total,
                    "total_pages": (total + limit - 1) // limit
                }
            )
            
        except HTTPException:
            raise
        
        except Exception as e:
            print(f"{AnsiColor.RED}INFO{AnsiColor.RESET}: {e}")
            raise HTTPException(status_code=500, detail="Internal server error")

    def update_admin(self, admin_id: str, payload: AdminUpdateRequest) -> GlobalResponse:
        try:
            # Cannot modify yourself
            if admin_id == current_admin.admin_id:
                raise HTTPException(status_code=400, detail="Cannot modify your own account")
            
            admin = self.db.query(AdminTable).filter(AdminTable.admin_id == admin_id).first()
            if not admin:
                raise HTTPException(status_code=404, detail="Admin not found")
            
            # Prevent changing the last super_admin
            if admin.is_super_admin and admin.role == AdminRole.SUPER_ADMIN.value:
                if payload.role and payload.role != AdminRoleEnum.SUPER_ADMIN:
                    raise HTTPException(status_code=400, detail="Cannot change role of the last super admin")
                if payload.is_active is False:
                    raise HTTPException(status_code=400, detail="Cannot deactivate the last super admin")
            
            # Update fields
            if payload.full_name is not None:
                admin.full_name = payload.full_name
            if payload.role is not None:
                admin.role = payload.role.value
            if payload.is_active is not None:
                admin.is_active = payload.is_active
            if payload.profile_image_url is not None:
                admin.profile_image_url = payload.profile_image_url
            
            admin.updated_at = datetime.now(timezone.utc)
            self.db.commit()
            self.db.refresh(admin)
            
            return GlobalResponse(
                success=True,
                message="Admin updated successfully",
                data={
                    "admin_id": admin.admin_id,
                    "full_name": admin.full_name,
                    "role": admin.role,
                    "is_active": admin.is_active
                }
            )
            
        except HTTPException:
            raise
        
        except Exception as e:
            print(f"{AnsiColor.RED}INFO{AnsiColor.RESET}: {e}")
            raise HTTPException(status_code=500, detail="Internal server error")

    def reset_admin_password(self, payload: AdminPasswordUpdateRequest) -> GlobalResponse:
        try:
            admin = self.db.query(AdminTable).filter(AdminTable.admin_id == payload.admin_id).first()
            if not admin:
                raise HTTPException(status_code=404, detail="Admin not found")
            
            # Update password
            admin.password_hash = Hashing.create_hash(payload.new_password)
            admin.updated_at = datetime.now(timezone.utc)
            
            # Invalidate all sessions for this admin
            self.db.query(AdminSessionTable).filter(
                AdminSessionTable.admin_id == payload.admin_id,
                AdminSessionTable.is_login == True
            ).update({
                "is_login": False,
                "logout_at": datetime.now(timezone.utc)
            })
            
            self.db.commit()
            
            return GlobalResponse(
                success=True,
                message="Password reset successfully. Admin will need to login again.",
                data={}
            )
            
        except HTTPException:
            raise

        except Exception as e:
            print(f"{AnsiColor.RED}INFO{AnsiColor.RESET}: {e}")
            raise HTTPException(status_code=500, detail="Internal server error")

    def delete_admin(self, admin_id: str)-> GlobalResponse:
        try:
            # Cannot delete yourself
            if admin_id == current_admin.admin_id:
                raise HTTPException(status_code=400, detail="Cannot delete your own account")
            
            admin = self.db.query(AdminTable).filter(AdminTable.admin_id == admin_id).first()
            if not admin:
                raise HTTPException(status_code=404, detail="Admin not found")
            
            # Prevent deleting the last super_admin
            if admin.is_super_admin:
                super_admin_count = self.db.query(AdminTable).filter(
                    AdminTable.is_super_admin == True,
                    AdminTable.is_active == True
                ).count()
                if super_admin_count <= 1:
                    raise HTTPException(status_code=400, detail="Cannot delete the last super admin")
            
            # Soft delete - deactivate instead of actual deletion
            admin.is_active = False
            admin.updated_at = datetime.now(timezone.utc)
            
            # Invalidate all sessions
            self.db.query(AdminSessionTable).filter(
                AdminSessionTable.admin_id == admin_id,
                AdminSessionTable.is_login == True
            ).update({
                "is_login": False,
                "logout_at": datetime.now(timezone.utc)
            })
            
            self.db.commit()
            
            return GlobalResponse(
                success=True,
                message="Admin deactivated successfully",
                data={}
            )
            
        except HTTPException:
            raise
        
        except Exception as e:
            print(f"{AnsiColor.RED}INFO{AnsiColor.RESET}: {e}")
            raise HTTPException(status_code=500, detail="Internal server error")

    def change_own_password(self, payload: AdminPasswordUpdateRequest) -> GlobalResponse:
        try:
            # Verify current password
            if not Hashing.verify_password(payload.current_password, current_admin.password_hash):
                raise HTTPException(status_code=401, detail="Current password is incorrect")
            
            # Update password
            current_admin.password_hash = Hashing.create_hash(payload.new_password)
            current_admin.updated_at = datetime.now(timezone.utc)
            
            # Invalidate all sessions except current
            self.db.query(AdminSessionTable).filter(
                AdminSessionTable.admin_id == current_admin.admin_id,
                AdminSessionTable.is_login == True
            ).update({
                "is_login": False,
                "logout_at": datetime.now(timezone.utc)
            })
            
            self.db.commit()
            
            return GlobalResponse(
                success=True,
                message="Password changed successfully. Please login again.",
                data={}
            )
            
        except HTTPException:
            raise
        
        except Exception as e:
            print(f"{AnsiColor.RED}INFO{AnsiColor.RESET}: {e}")
            raise HTTPException(status_code=500, detail="Internal server error")

    def get_user_details(self, user_id: str) -> GlobalResponse:
        try:
            user: AccountTable = self.db.query(AccountTable).filter(
                AccountTable.account_id == user_id
            ).first()

            if not user:
                raise HTTPException(status_code=404, detail="User not found")

            user_profile: UserProfileTable = user.user_profile
            wallet: WalletTable = user.wallet
            settings: SettingsTable = user.settings
            user_kyc: KYCTable = user.user_kyc

            phone = (
                f"{user.country_code or ''}{user.phone_number}"
                if user.phone_number
                else None
            )
            
            return GlobalResponse(
                success=True,
                message="User details retrieved successfully",
                data={
                    "user": {
                        "user_id": user.account_id,
                        "full_name": user_profile.full_name,
                        "email": user.email_address,
                        "phone": phone,
                        "profile_image_url": user_profile.profile_image_url,
                        "phone_verified": True,
                        "email_verified": True,
                        "created_at": user.created_at,
                        "updated_at": user.updated_at
                    },
                    "wallet": {
                        "user_id": wallet.account_id if wallet else None,
                        "balance": wallet.available_balance if wallet else 0,
                        "currency": wallet.currency if wallet else "BDT",
                        "last_updated": wallet.last_updated if wallet else None
                    },
                    "settings": {
                        "allow_notifications": settings.allow_notifications if settings else True,
                        "dark_mode": settings.theme if settings else False,
                        "language": settings.language if settings else "en",
                        "account_locked": settings.account_locked if settings else False,
                        "kyc_status": user_kyc.kyc_status if user_kyc else "pending",
                        "kyc_verified_at": user_kyc.updated_at if user_kyc else None,
                    }
                }
            )
            
        except HTTPException:
            raise

        except Exception as e:
            print(f"{AnsiColor.RED}INFO{AnsiColor.RESET}: {e}")
            raise HTTPException(status_code=500, detail="Internal server error")







    
