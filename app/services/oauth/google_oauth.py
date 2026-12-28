import uuid

from fastapi import Request, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from google.oauth2 import id_token
from google.auth.transport import requests

from app.models import AccountTable, SessionTable, UserProfileTable
from app.enums import NotificationType
from app.constants import ENV, String
from app.core.logger import app_logger
from app.schema import GoogleLoginRequest, GlobalResponse, LinkGoogleAccountRequest

from app.services.notification.notification_services import NotificationServices, NotificationData, NotificationEvent

from app.services.auth.token_service import TokenService
from app.services.auth.user_repository import UserRepository
from app.services.auth.auth_settings import require_login_enabled, require_setting_enabled


class GoogleOauth(UserRepository):
    def __init__(
        self,
        db: Session,
        background_tasks: BackgroundTasks,
        request: Request,
    ):
        self.db = db
        self.background_tasks = background_tasks
        self.request = request
        super().__init__(self.db)

    def google_login(
        self,
        payload: GoogleLoginRequest
    ) -> GlobalResponse:
        try:
            require_login_enabled(self.db)
            require_setting_enabled(
                self.db,
                "auth_settings",
                "google_login_enabled",
                "Google login is currently disabled",
                default=False,
            )
            token_id: str = payload.token_id
            device_uuid: str = payload.token_id
            device_name: str = payload.token_id
            device_type: str = payload.token_id
            platform: str = payload.token_id

            # 🔑 Verify token
            idinfo = id_token.verify_oauth2_token(
                token_id,
                requests.Request(),
                audience=ENV.GOOGLE_CLIENT_ID
            )
            
            google_id = idinfo["sub"]
            email_address = idinfo.get("email")
            email_verified = idinfo.get("email_verified")
            full_name =  idinfo.get("name")
            profile_image_url = idinfo.get("picture")

            # print(google_id)

            # Request info
            ip_address: str = self.request.client.host
            user_agent: str = self.request.headers.get("user-agent")
            auth: str = self.request.headers.get("authorization")
            path: str = self.request.url.path
            query: dict = dict(self.request.query_params)
            cookies: dict = self.request.cookies

            # print(f"{email_address} {email_verified}")
            if (not email_address or not email_verified):
                raise HTTPException(
                    status_code=400,
                    detail=String.EMAIL_OR_PHONE_REQUIRED
                )
            
            user: AccountTable = self.check_user_already_exists(
                email=email_address
            )

            # login
            if user:
                if (user.link_google and user.link_google != google_id):
                    raise HTTPException(
                        status_code=409,
                        detail=String.USER_ALRADY_EXISTS
                    )
                
                if not user.link_google:
                    user.link_google = google_id
                    self.db.commit()
                    self.db.refresh(user)
            
            session_id = str(uuid.uuid4())
            token_id = str(uuid.uuid4())

            # Generate access token
            tokenService = TokenService()
            
            access_token = tokenService.create_access_token(
                account_id=user.account_id,
                token_id=token_id,
                session_id=session_id
            )
            refresh_token = tokenService.create_refresh_token(
                token_id=token_id,
                account_id=user.account_id,
                session_id=session_id,
                device_uuid=device_uuid
            )

            session = SessionTable(
                session_id=session_id,
                account_id=user.account_id,
                fcm_token=None,
                device_uuid=device_uuid,
                device_name=device_name,
                device_type=device_type,
                platform=platform,
                last_ip_address=ip_address,
                is_login=True,
                otp_verified=True
            )
            self.db.add(session)
            self.db.commit()
            app_logger.info("Google login succeeded: account_id=%s", user.account_id)
            
            return GlobalResponse(
                success=True,
                message="Login Successful",
                data={
                    "user_id": user.account_id,
                    "access_token": access_token,
                    "refresh_token": refresh_token,
                    "email_address": user.email_address,
                    "phone_number": None
                }
            )
        
        except HTTPException:
            self.db.rollback()
            raise

        except ValueError:
            self.db.rollback()
            app_logger.warning("Google login rejected: invalid identity token")
            raise HTTPException(status_code=401, detail=String.INVALID_TOKEN)

        except Exception as e:
            self.db.rollback()
            app_logger.exception("Google login failed")
            raise HTTPException(status_code=500, detail=String.SERVER_ERROR)

    def link_google(
        self,
        payload: LinkGoogleAccountRequest,
        request: Request,
        background_tasks: BackgroundTasks,
        db: Session
    ):
        try:
            user_agent: str = self.request.headers.get("User-Agent")
            device_uuid: str = self.request.headers.get("X-Device-UUID")
            device_name: str = self.request.headers.get("X-Device-Name")
            device_type: str = self.request.headers.get("X-Device-Type")
            platform: str = self.request.headers.get("X-Platform")
            token_id: str = payload.token_id

            user: AccountTable = request.state.user
            user_profile: UserProfileTable = user.user_profile

            idinfo = id_token.verify_oauth2_token(
                token_id,
                requests.Request(),
                ENV.GOOGLE_CLIENT_ID
            )

            email_address = idinfo.get("email")
            email_verified = idinfo.get("email_verified")
            full_name = idinfo.get("name")
            profile_image_url = idinfo.get("picture")

            if not email_address:
                raise HTTPException(status_code=400, detail="Google account email not found")

            if user.email_address.lower() != email_address.lower():
                raise HTTPException(status_code=409, detail="Google account email does not match")

            
            if profile_image_url and not user_profile.profile_image_url:
                user_profile.profile_image_url = profile_image_url


            ip: str = request.client.host

            notificationServices = NotificationServices(
                db=db,
                background_tasks=background_tasks
            )

            notificationServices.send_notification(
                NotificationData(
                    user_id=user.account_id,
                    title="Google Account Linked",
                    template="admin.custom",
                    context={
                        "body": "Your Google account was linked successfully.",
                    },
                    noty_type=NotificationType.ALERT,
                    push=True,
                    sms=False,
                    email=False
                )
            )

            db.commit()
            db.refresh(user)
            app_logger.info("Google account linked: account_id=%s", user.account_id)

            return GlobalResponse(
                success=True,
                message="Google account linked successfully",
                data={}
            )
        
        except HTTPException:
            raise

        except Exception as e:
            app_logger.exception("Google account linking failed")
            raise HTTPException(status_code=500, detail=String.SERVER_ERROR)



