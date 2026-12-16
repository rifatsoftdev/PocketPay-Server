
from app.templates.notifications.base import (
    notification_response,
    notification_brand,
)


class GeneralNotification:

    @staticmethod
    def notification(title: str, message: str, screen: str = "home"):
        return notification_response(
            title=notification_brand(title),
            body=message,
            data={
                "type": "general",
                "screen": screen,
            },
        )

    @staticmethod
    def account_deleted():
        return notification_response(
            title=notification_brand("Account Deleted"),
            body="Your PocketPay account has been deleted.",
            data={
                "type": "account_deleted",
                "screen": "home",
            },
        )

    @staticmethod
    def policy_updated(policy_name: str):
        return notification_response(
            title=notification_brand("Policy Updated"),
            body=f"Our {policy_name} has been updated.",
            data={
                "type": "policy_updated",
                "screen": "settings",
            },
        )
