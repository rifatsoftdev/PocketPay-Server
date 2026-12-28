# PocketPay-Server/app/templates/emails/wallet.py

from app.templates.emails.base import (
    email_response, content_wrapper, heading,
    paragraph, info_box, small_note,
)



class WalletEmailTemplates:

    @staticmethod
    def wallet_created(name: str, currency: str, wallet_id: str):
        content = (
            heading("Wallet Created Successfully")
            + paragraph(f"Hello, {name}. Your PocketPay wallet has been created.")
            + info_box({
                "Wallet ID": wallet_id,
                "Currency": currency,
                "Status": "Created",
            })
        )

        return email_response(
            "PocketPay Wallet Created",
            content_wrapper(content),
        )

    @staticmethod
    def wallet_activated(name: str, wallet_id: str):
        content = (
            heading("Wallet Activated")
            + paragraph(
                f"Hello, {name}. Your PocketPay wallet is now active."
            )
            + info_box({
                "Wallet ID": wallet_id,
                "Status": "Active",
            })
        )

        return email_response(
            "Wallet Activated - PocketPay",
            content_wrapper(content),
        )

    @staticmethod
    def wallet_suspended(name: str, wallet_id: str, reason: str):
        content = (
            heading("Wallet Suspended")
            + paragraph(
                f"Hello, {name}. Your PocketPay wallet has been suspended."
            )
            + info_box({
                "Wallet ID": wallet_id,
                "Reason": reason,
                "Status": "Suspended",
            })
            + small_note(
                "Please contact support for further assistance."
            )
        )

        return email_response(
            "Wallet Suspended - PocketPay",
            content_wrapper(content),
        )

    @staticmethod
    def wallet_reactivated(name: str, wallet_id: str):
        content = (
            heading("Wallet Reactivated")
            + paragraph(
                f"Hello, {name}. Your PocketPay wallet has been reactivated."
            )
            + info_box({
                "Wallet ID": wallet_id,
                "Status": "Active",
            })
        )

        return email_response(
            "Wallet Reactivated - PocketPay",
            content_wrapper(content),
        )

    @staticmethod
    def wallet_low_balance(
        name: str,
        balance: str,
        currency: str,
        threshold: str,
    ):
        content = (
            heading("Low Wallet Balance")
            + paragraph(
                f"Hello, {name}. Your wallet balance is below your configured threshold."
            )
            + info_box({
                "Current Balance": f"{balance} {currency}",
                "Alert Threshold": f"{threshold} {currency}",
            })
            + small_note(
                "This is a balance notification from PocketPay."
            )
        )

        return email_response(
            "Low Wallet Balance Alert - PocketPay",
            content_wrapper(content),
        )
