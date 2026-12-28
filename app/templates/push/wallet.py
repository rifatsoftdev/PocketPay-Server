# PocketPay-Server/app/templates/push/wallet.py

from app.templates.push.base import (
    notification_response,
    notification_brand,
)



class WalletPushTemplates:
    @staticmethod
    def wallet_created(name: str, currency: str, wallet_id: str):
        return notification_response(
            title=notification_brand("Wallet Created"),
            body=f"Your {currency} PocketPay wallet was created successfully.",
            data={"type": "wallet_created", "wallet_id": wallet_id, "screen": "wallet"},
        )

    @staticmethod
    def wallet_activated(name: str, wallet_id: str):
        return notification_response(
            title=notification_brand("Wallet Activated"),
            body=f"Your PocketPay wallet {wallet_id} is now active.",
            data={"type": "wallet_activated", "wallet_id": wallet_id, "screen": "wallet"},
        )

    @staticmethod
    def wallet_suspended():
        return notification_response(
            title=notification_brand("Wallet Suspended"),
            body="Your wallet has been suspended. Contact support.",
            data={
                "type": "wallet_suspended",
                "screen": "wallet",
            },
        )

    @staticmethod
    def wallet_reactivated():
        return notification_response(
            title=notification_brand("Wallet Reactivated"),
            body="Your wallet is active again.",
            data={
                "type": "wallet_reactivated",
                "screen": "wallet",
            },
        )

    @staticmethod
    def wallet_low_balance(balance: str, currency: str):
        return notification_response(
            title=notification_brand("Low Wallet Balance"),
            body=f"Your current wallet balance is {balance} {currency}.",
            data={
                "type": "low_balance",
                "screen": "wallet",
            },
        )
