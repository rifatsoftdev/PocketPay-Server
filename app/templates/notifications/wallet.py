
from app.templates.notifications.base import (
    notification_response,
    notification_brand,
)


class WalletNotification:

    @staticmethod
    def created():
        return notification_response(
            title=notification_brand("Wallet Created"),
            body="Your PocketPay wallet has been created successfully.",
            data={
                "type": "wallet_created",
                "screen": "wallet",
            },
        )

    @staticmethod
    def suspended():
        return notification_response(
            title=notification_brand("Wallet Suspended"),
            body="Your wallet has been suspended. Contact support.",
            data={
                "type": "wallet_suspended",
                "screen": "wallet",
            },
        )

    @staticmethod
    def reactivated():
        return notification_response(
            title=notification_brand("Wallet Reactivated"),
            body="Your wallet is active again.",
            data={
                "type": "wallet_reactivated",
                "screen": "wallet",
            },
        )

    @staticmethod
    def low_balance(balance: str, currency: str):
        return notification_response(
            title=notification_brand("Low Wallet Balance"),
            body=f"Your current wallet balance is {balance} {currency}.",
            data={
                "type": "low_balance",
                "screen": "wallet",
            },
        )
