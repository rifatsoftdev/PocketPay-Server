# PocketPay-Server/app/templates/sms/kyc.py

from app.templates.sms.base import sms_response, sms_brand



class KYCSMSTemplates:

    @staticmethod
    def kyc_submitted():
        return sms_response(
            sms_brand(
                "Your KYC application has been submitted successfully."
            )
        )

    @staticmethod
    def kyc_under_review():
        return sms_response(
            sms_brand(
                "Your KYC application is currently under review."
            )
        )

    @staticmethod
    def kyc_approved():
        return sms_response(
            sms_brand(
                "Congratulations! Your PocketPay KYC verification has been approved."
            )
        )

    @staticmethod
    def kyc_rejected(reason: str):
        return sms_response(
            sms_brand(
                f"Your KYC verification was rejected. Reason: {reason}. "
                "Please contact support."
            )
        )

    @staticmethod
    def kyc_additional_documents():
        return sms_response(
            sms_brand(
                "Additional documents are required for your KYC verification. "
                "Please check your PocketPay account."
            )
        )

