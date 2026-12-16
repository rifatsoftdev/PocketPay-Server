
from app.templates.sms.base import sms_response, sms_brand


class WalletSMS:

    @staticmethod
    def created(currency: str):
        return sms_response(
            sms_brand(
                f"Your PocketPay {currency} wallet has been created successfully."
            )
        )

    @staticmethod
    def activated():
        return sms_response(
            sms_brand("Your PocketPay wallet is now active.")
        )

    @staticmethod
    def suspended():
        return sms_response(
            sms_brand(
                "Your PocketPay wallet has been suspended. "
                "Contact support for assistance."
            )
        )

    @staticmethod
    def reactivated():
        return sms_response(
            sms_brand("Your PocketPay wallet has been reactivated.")
        )

    @staticmethod
    def low_balance(balance: str, currency: str):
        return sms_response(
            sms_brand(
                f"Your wallet balance is low. Current balance: "
                f"{balance} {currency}."
            )
        )
