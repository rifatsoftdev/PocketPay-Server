
from app.templates.notifications.base import (
    notification_response,
    notification_brand,
)


class AuthenticationNotification:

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
    def email_verified():
        return notification_response(
            title=notification_brand("Email Verified"),
            body="Your email address has been verified successfully.",
            data={
                "type": "email_verified",
                "screen": "profile",
            },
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
