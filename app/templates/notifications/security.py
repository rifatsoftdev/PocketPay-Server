
from app.templates.notifications.base import (
    notification_response,
    notification_brand,
)


class SecurityNotification:

    @staticmethod
    def new_login(device_name: str):
        return notification_response(
            title=notification_brand("New Login Detected"),
            body=f"Your account was accessed from {device_name}.",
            data={
                "type": "new_login",
                "screen": "security",
            },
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
    def session_revoked():
        return notification_response(
            title=notification_brand("Session Revoked"),
            body="A login session has been revoked.",
            data={
                "type": "session_revoked",
                "screen": "sessions",
            },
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
