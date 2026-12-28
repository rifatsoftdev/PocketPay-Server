# PocketPay-Server/app/templates/sms/wallet.py

from app.templates.sms.base import sms_response, sms_brand



class WalletSMSTemplates:
    @staticmethod
    def wallet_created(name: str, currency: str, wallet_id: str):
        return sms_response(
            sms_brand(f"Your {currency} PocketPay wallet was created successfully.")
        )

    @staticmethod
    def wallet_activated(currency: str):
        return sms_response(
            sms_brand(
                f"Your PocketPay {currency} wallet is now active."
            )
        )

    @staticmethod
    def wallet_suspended():
        return sms_response(
            sms_brand(
                "Your PocketPay wallet has been suspended. "
                "Contact support for assistance."
            )
        )

    @staticmethod
    def wallet_reactivated():
        return sms_response(
            sms_brand("Your PocketPay wallet has been reactivated.")
        )

    @staticmethod
    def wallet_low_balance(balance: str, currency: str):
        return sms_response(
            sms_brand(
                f"Your wallet balance is low. Current balance: "
                f"{balance} {currency}."
            )
        )
