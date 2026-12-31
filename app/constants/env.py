# PocketPay-Server/app/constants/env.py

import dotenv
import os

from decimal import Decimal



dotenv.load_dotenv()


class ENV:
    # Cloudinary Configuration
    CLOUDINARY_CLOUD_NAME: str = os.getenv("CLOUDINARY_CLOUD_NAME")
    CLOUDINARY_API_KEY: str = os.getenv("CLOUDINARY_API_KEY")  
    CLOUDINARY_API_SECRET: str = os.getenv("CLOUDINARY_API_SECRET")

    # DataBase Configuration
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./pocketpay.db")

    # Default Admin Configuration
    DEFAULT_ADMIN_EMAIL: str = os.getenv("DEFAULT_ADMIN_EMAIL")
    DEFAULT_ADMIN_PHONE: str = os.getenv("DEFAULT_ADMIN_PHONE")
    DEFAULT_ADMIN_PASSWORD: str = os.getenv("DEFAULT_ADMIN_PASSWORD")
    DEFAULT_ADMIN_NAME: str = os.getenv("DEFAULT_ADMIN_NAME")
    
    # Default User Configuration
    DEFAULT_USER_EMAIL: str = os.getenv("DEFAULT_USER_EMAIL")
    DEFAULT_USER_PHONE: str = os.getenv("DEFAULT_USER_PHONE")
    DEFAULT_USER_PASSWORD: str = os.getenv("DEFAULT_USER_PASSWORD")
    DEFAULT_USER_NAME: str = os.getenv("DEFAULT_USER_NAME")

    # Firebase Configuration
    GOOGLE_FIREBASE_CREDENTIALS_PATH: str = os.getenv("GOOGLE_FIREBASE_CREDENTIALS_PATH")
    GOOGLE_CLIENT_ID: str = os.getenv("GOOGLE_CLIENT_ID")

    # JWT Configuration
    JWT_SECRET_KEY: str = os.getenv("JWT_SECRET_KEY")
    JWT_SECRET_PASSWORD: str = os.getenv("JWT_SECRET_PASSWORD")
    JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM")
    JWT_ACCESS_EXPIRE_MIN: int = int(os.getenv("JWT_ACCESS_EXPIRE_MIN"))
    JWT_REFRESH_EXPIRE_DAY: int = int(os.getenv("JWT_REFRESH_EXPIRE_DAY"))
    JWT_OTP_TOKEN_EXPIRE_MIN: int = int(os.getenv("JWT_OTP_TOKEN_EXPIRE_MIN"))
    JWT_PASS_RST_TOKEN_EXPIRE_MIN: int = int(os.getenv("JWT_PASS_RST_TOKEN_EXPIRE_MIN"))
    JWT_SALT: str = os.getenv("JWT_SALT")

    # Rewards Configuration
    NEW_USER_REWARD_WITH_REFERRAL: Decimal = Decimal(os.getenv("NEW_USER_REWARD_WITH_REFERRAL"))
    NEW_USER_REWARD_WITH_NO_REFERRAL: Decimal = Decimal(os.getenv("NEW_USER_REWARD_WITH_NO_REFERRAL"))
    NEW_USER_USER_REFERRAL_REWARD: Decimal = Decimal(os.getenv("NEW_USER_USER_REFERRAL_REWARD"))
    
    # SMTP Email Configuration
    SMTP_EMAIL_ADDRESS: str = os.getenv("SMTP_EMAIL_ADDRESS")
    SMTP_EMAIL_PASSWORD: str = os.getenv("SMTP_EMAIL_PASSWORD")
    SMTP_SERVER: str = os.getenv("SMTP_SERVER")
    SMTP_PORT: int = int(os.getenv("SMTP_PORT"))
    SMTP_EMAIL_USE_TLS: bool = bool(os.getenv("SMTP_EMAIL_USE_TLS"))
    SMTP_EMAIL_USE_SSL: bool = bool(os.getenv("SMTP_EMAIL_USE_SSL"))

    # Resend Configuration
    EMAIL_PROVIDER: str = os.getenv("EMAIL_PROVIDER", "resend").strip().lower()
    RESEND_API_KEY: str = os.getenv("RESEND_API_KEY", None)
    RESEND_SENDER_EMAIL: str = os.getenv("RESEND_SENDER_EMAIL")

    # Redis Configuration
    REDIS_URL: str = os.getenv("REDIS_URL", "memory://")

    # Service Charge Configuration
    SERVICE_CHARGE: Decimal = Decimal(os.getenv("SERVICE_CHARGE"))

    # Server Version Configuration
    SERVER_VERSION: str = os.getenv("SERVER_VERSION")
    SERVER_DEBUG: bool = bool(os.getenv("SERVER_DEBUG"))
    SERVER_ALLOW_HEADERS: dict = os.getenv("SERVER_ALLOW_HEADERS").split(",")
    SERVER_ALLOWED_ORIGINS: dict = os.getenv("SERVER_ALLOWED_ORIGINS").split(",")
    SERVER_LOG_DIR: str = os.getenv("SERVER_LOG_DIR", "")
    SERVER_LOG_LEVEL: str = os.getenv("SERVER_LOG_LEVEL")

    # Sendgrid Configuration
    SENDGRID_SENDER_EMAIL: str = os.getenv("SENDGRID_SENDER_EMAIL")
    SENDGRID_API_KEY: str = os.getenv("SENDGRID_API_KEY")

    # Telegram Configuration
    TELEGRAM_BOT_TOKEN: str = os.getenv("TELEGRAM_BOT_TOKEN")

   


# if __name__ == "__main__":
#     print(ENV.EMAIL_USE_TLS)
#     print(ENV.EMAIL_USE_SSL)
