from fastapi import HTTPException, BackgroundTasks, Request, status
from sqlalchemy.orm import Session
from datetime import datetime, timezone
from google.oauth2 import id_token
from google.auth.transport import requests
import uuid

from app.constants import AnsiColor, ENV, String
from app.utils import Generators, Hashing, Validator, Helpers
from app.models import AccountTable, SettingsTable, SessionTable, WalletTable, NotificationTable, CountryTable
from app.schema import RegisterRequest, GlobalResponse, PhoneEmailVerificationRequest

from app.services.wallet.wallet_service import WalletService
from app.services.notification.noticication_services import NotificationServices, NotificationData
from app.services.auth.user_repository import UserRepository
from app.services.redis_manager import redis_manager

from app.integrations.email.smtp_email import SMTPEmail


def send_registration_otp_email(email_address: str, otp: str) -> bool:
    body = f"""
    <html>
      <body style="font-family: Arial, sans-serif; color: #333;">
        <h2>Your PocketPay verification code</h2>
        <p>Your OTP code is:</p>
        <p style="font-size: 28px; font-weight: bold; letter-spacing: 6px;">{otp}</p>
        <p>This code expires in 5 minutes. If you did not request it, ignore this email.</p>
      </body>
    </html>
    """
    return SMTPEmail().send_email(
        to_email=email_address,
        subject="Your PocketPay OTP code",
        body=body
    )


class RegistrationService(WalletService, UserRepository):
    def __init__(
        self,
        db: Session,
        background_tasks: BackgroundTasks,
        request: Request,
    ):
        self.db = db
        self.background_tasks = background_tasks
        self.request = request
    
    
    async def register(
        self,
        payload: RegisterRequest
    ) -> GlobalResponse:
        """Register a user and apply referral/welcome rewards."""
        try:
            authorization: str = self.request.headers.get("Authorization")
            user_agent: str = self.request.headers.get("User-Agent")
            device_uuid: str = self.request.headers.get("X-Device-UUID")
            device_name: str = self.request.headers.get("X-Device-Name")
            device_type: str = self.request.headers.get("X-Device-Type")
            platform: str = self.request.headers.get("X-Platform")
            
            country: CountryTable = self.db.query(CountryTable).filter(
                CountryTable.country_code == payload.country_code
            ).first()
            
            # Check Valid Phone Number
            if (payload.phone_number and not Validator.validate_phone(payload.country_code+payload.phone_number, country.country_iso)):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=String.INVALID_PHONE_NUMBER
                )

            # cleck Alrady exist
            user: AccountTable = self.check_user_already_exists(
                email_address=payload.email_address,
                phone_number=payload.phone_number,
                country_code=payload.country_code
            )

            if user:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="User already exists."
                )

            # save data on redis for phone and email veryfication
            registration_id = str(uuid.uuid4())
            redis_key = f"registration:{registration_id}"

            registration_data = {
                "full_name": payload.full_name,
                "email_address": str(payload.email_address),
                "phone_number": payload.phone_number,
                "country_code": payload.country_code,
                "password_hash": Hashing.create_hash(payload.user_password),
                "referral_account": payload.referral_account or None,

                "device_uuid": device_uuid,
                "device_name": device_name,
                "device_type": device_type,
                "platform": platform,

                "email_verified": "false",
                "phone_verified": "false"
            }

            await redis_manager.set(
                key=redis_key,
                value=registration_data,
                expire=300
            )


            # Generate and store separate OTPs for email and phone verification.
            make_phone_otp = Generators.generate_otp()
            await redis_manager.set(
                key=f"registration:{registration_id}:phone",
                value=make_phone_otp,
                expire=300
            )
            
            make_email_otp = Generators.generate_otp()
            await redis_manager.set(
                key=f"registration:{registration_id}:email",
                value=make_email_otp,
                expire=300
            )

            # Send the email OTP in the background.
            self.background_tasks.add_task(
                send_registration_otp_email,
                str(payload.email_address),
                make_email_otp
            )

            # TODO: Add an SMS provider and send `make_phone_otp` to
            # `payload.country_code + payload.phone_number`.

            return GlobalResponse(
                success=True,
                message="Registration started. Verify using the email OTP and the phone OTP once SMS delivery is configured.",
                data={
                    "registration_id": registration_id,
                    "email": payload.email_address,
                    "phone": payload.country_code+payload.phone_number
                },
                next_step={
                    "api": "auth/register-verification",
                    "methode": "POST",
                    "payload": {
                        "registration_id": "str",
                        "phone_otp": "str",
                        "email_otp": "str"
                    }
                }
            )

        except HTTPException:
            self.db.rollback()
            raise

        except Exception as e:
            self.db.rollback()
            print(f"{AnsiColor.RED}INFO{AnsiColor.RESET}:     {e}")
            raise HTTPException(status_code=500, detail=String.SERVER_ERROR)

    async def register_verification(
        self,
        payload: PhoneEmailVerificationRequest
    ):
        try:
            authorization: str = self.request.headers.get("Authorization")
            user_agent: str = self.request.headers.get("User-Agent")
            device_uuid: str = self.request.headers.get("X-Device-UUID")
            device_name: str = self.request.headers.get("X-Device-Name")
            device_type: str = self.request.headers.get("X-Device-Type")
            platform: str = self.request.headers.get("X-Platform")
            
            redis_key = f"registration:{payload.registration_id}"

            registration_data = await redis_manager.get(redis_key)
            registration_email_otp = await redis_manager.get(f"registration:{payload.registration_id}:email")
            registration_phone_otp = await redis_manager.get(f"registration:{payload.registration_id}:phone")

            if not registration_data:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Registration data not found or expired. Please register again."
                )

            if registration_email_otp != payload.email_otp:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid email OTP. Please check the OTP and try again."
                )

            if registration_phone_otp != payload.phone_otp:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid phone OTP. Please check the OTP and try again."
                )

            await redis_manager.delete(redis_key)
            await redis_manager.delete(f"registration:{payload.registration_id}:email")
            await redis_manager.delete(f"registration:{payload.registration_id}:phone")
            
            created_user: AccountTable = self.create_new_user(
                full_name=registration_data.get("full_name"),
                email_address=registration_data.get("email_address"),
                phone_number=registration_data.get("phone_number"),
                country_code=registration_data.get("country_code"),
                user_password=registration_data.get("password_hash"),
                profile_image_url=String.DEMO_PROFILE_IMAGE_URL,
                referral_account=registration_data.get("referral_account"),
                device_uuid=registration_data.get("device_uuid"),
                device_name=registration_data.get("device_name"),
                device_type=registration_data.get("device_type"),
                platform=registration_data.get("platform"),
                password_is_hashed=True
            )

            if not created_user:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="Failed to create user. Please try again."
                )

            self.db.commit()
            self.db.refresh(created_user)

            return GlobalResponse(
                success=True,
                message="Verification successful. Your account has been created. Please Login to continue.",
                data={
                    "account_id": created_user.account_id
                },
                next_step={
                    # "api": "auth/login",
                    # "methode": "POST",
                    # "payload": {
                    #     "email_address": "str",
                    #     "phone_otp": "str",
                    #     "email_otp": "str"
                    # }
                }
            )

        except HTTPException:
            self.db.rollback()
            raise

        except Exception as e:
            self.db.rollback()
            print(f"{AnsiColor.RED}INFO{AnsiColor.RESET}:     {e}")
            raise HTTPException(status_code=500, detail=String.SERVER_ERROR)

        
