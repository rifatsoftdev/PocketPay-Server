
from app.templates.sms.base import sms_response, sms_brand


class GeneralSMS:

    @staticmethod
    def account_deleted():
        return sms_response(
            sms_brand("Your PocketPay account has been deleted successfully.")
        )

    @staticmethod
    def account_reactivated():
        return sms_response(
            sms_brand("Your PocketPay account has been reactivated.")
        )

    @staticmethod
    def account_deletion_requested():
        return sms_response(
            sms_brand(
                "Your account deletion request has been received."
            )
        )

    @staticmethod
    def notification(message: str):
        return sms_response(
            sms_brand(message)
        )
