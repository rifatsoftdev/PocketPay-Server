# PocketPay-Server/app/templates/push/general.py

from app.templates.push.base import (
    notification_response,
    notification_brand,
)



class GeneralPushTemplates:

    @staticmethod
    def general_notification(title: str, message: str, screen: str = "home"):
        return notification_response(
            title=notification_brand(title),
            body=message,
            data={
                "type": "general",
                "screen": screen,
            },
        )

    @staticmethod
    def account_deletion_requested(name: str = "there", request_id: str = ""):
        reference = f" Reference: {request_id}." if request_id else ""
        return notification_response(
            title=notification_brand("Account Deletion Requested"),
            body=f"Hello {name}, we received your account deletion request.{reference}",
            data={"type": "account_deletion_requested", "screen": "settings"},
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
    def account_reactivated(name: str):
        return notification_response(
            title=notification_brand("Account Reactivated"),
            body=f"Hello {name}, your PocketPay account is active again.",
            data={"type": "account_reactivated", "screen": "home"},
        )

    @staticmethod
    def terms_updated(name: str, version: str, policy_url: str):
        return notification_response(
            title=notification_brand("Terms Updated"),
            body=f"Hello {name}, the terms were updated to version {version}.",
            data={"type": "terms_updated", "policy_url": policy_url, "screen": "settings"},
        )

    @staticmethod
    def privacy_policy_updated(policy_name: str):
        return notification_response(
            title=notification_brand("Policy Updated"),
            body=f"Our {policy_name} has been updated.",
            data={
                "type": "policy_updated",
                "screen": "settings",
            },
        )
