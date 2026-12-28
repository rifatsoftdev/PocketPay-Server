# PocketPay-Server/app/templates/push/security.py

from app.templates.push.base import (
    notification_response,
    notification_brand,
)



class SecurityPushTemplates:

    @staticmethod
    def welcome(name: str):
        return notification_response(
            title=notification_brand("Welcome!"),
            body=f"Welcome {name}! Your PocketPay account is ready.",
            data={
                "type": "welcome",
                "screen": "home",
            },
        )

    @staticmethod
    def verification_otp(name: str, otp: str, expires_in: int = 5):
        return notification_response(
            title=notification_brand("Verification Code"),
            body=f"Hello {name}, your verification code is {otp}. It expires in {expires_in} minutes.",
            data={"type": "verification_otp", "screen": "security"},
        )

    @staticmethod
    def password_reset(name: str, reset_url: str, expires_in: int = 15):
        return notification_response(
            title=notification_brand("Password Reset"),
            body=f"Hello {name}, use the password reset link. It expires in {expires_in} minutes.",
            data={"type": "password_reset", "reset_url": reset_url, "screen": "security"},
        )

    @staticmethod
    def password_changed():
        return notification_response(
            title=notification_brand("Password Changed"),
            body="Your password has been changed successfully.",
            data={
                "type": "password_changed",
                "screen": "security",
            },
        )

    @staticmethod
    def new_login_detected(device_name: str):
        return notification_response(
            title=notification_brand("New Login Detected"),
            body=f"Your account was accessed from {device_name}.",
            data={
                "type": "new_login",
                "screen": "security",
            },
        )

    @staticmethod
    def new_device_detected(name: str, device_name: str, login_time: str):
        return notification_response(
            title=notification_brand("New Device Detected"),
            body=f"Hello {name}, a new device ({device_name}) accessed your account at {login_time}.",
            data={"type": "new_device_detected", "screen": "security"},
        )

    @staticmethod
    def suspicious_login():
        return notification_response(
            title=notification_brand("Security Alert"),
            body="Suspicious login activity detected. Please review your account.",
            data={
                "type": "suspicious_login",
                "screen": "security",
            },
        )

    @staticmethod
    def email_changed(name: str, new_email: str):
        return notification_response(
            title=notification_brand("Email Changed"),
            body=f"Hello {name}, your account email was changed to {new_email}.",
            data={"type": "email_changed", "screen": "security"},
        )

    @staticmethod
    def phone_changed():
        return notification_response(
            title=notification_brand("Phone Number Changed"),
            body="Your account phone number was changed. Contact support if you did not make this change.",
            data={"type": "phone_changed", "screen": "security"},
        )

    @staticmethod
    def account_locked():
        return notification_response(
            title=notification_brand("Account Locked"),
            body="Your account has been locked. Contact support for assistance.",
            data={
                "type": "account_locked",
                "screen": "support",
            },
        )
