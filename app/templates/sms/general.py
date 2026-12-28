# PocketPay-Server/app/templates/sms/general.py

from app.templates.sms.base import sms_response, sms_brand



class GeneralSMSTemplates:

    @staticmethod
    def general_notification(message: str):
        return sms_response(
            sms_brand(message)
        )

    @staticmethod
    def account_deletion_requested():
        return sms_response(
            sms_brand(
                "Your account deletion request has been received."
            )
        )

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
    def terms_updated(name: str, version: str, policy_url: str):
        return sms_response(
            sms_brand(f"Hello {name}, our terms were updated to version {version}. Visit {policy_url}")
        )

    @staticmethod
    def privacy_policy_updated(name: str, version: str, policy_url: str):
        return sms_response(
            sms_brand(f"Hello {name}, our privacy policy was updated to version {version}. Visit {policy_url}")
        )
