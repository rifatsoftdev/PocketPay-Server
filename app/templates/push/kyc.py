# PocketPay-Server/app/templates/push/kyc.py

from app.templates.push.base import (
    notification_response,
    notification_brand,
)



class KYCPushTemplates:

    @staticmethod
    def kyc_submitted():
        return notification_response(
            title=notification_brand("KYC Submitted"),
            body="Your KYC application has been submitted successfully.",
            data={
                "type": "kyc_submitted",
                "screen": "kyc",
            },
        )

    @staticmethod
    def kyc_under_review(name: str, reference_id: str):
        return notification_response(
            title=notification_brand("KYC Under Review"),
            body=f"Hello {name}, your KYC application is under review.",
            data={"type": "kyc_under_review", "reference_id": reference_id, "screen": "kyc"},
        )

    @staticmethod
    def kyc_approved():
        return notification_response(
            title=notification_brand("KYC Approved"),
            body="Congratulations! Your identity verification is approved.",
            data={
                "type": "kyc_approved",
                "screen": "kyc",
            },
        )

    @staticmethod
    def kyc_rejected(reason: str):
        return notification_response(
            title=notification_brand("KYC Rejected"),
            body=f"Your KYC verification was rejected. Reason: {reason}",
            data={
                "type": "kyc_rejected",
                "screen": "kyc",
            },
        )

    @staticmethod
    def kyc_additional_documents():
        return notification_response(
            title=notification_brand("Additional Documents Required"),
            body="Please submit additional documents to complete KYC.",
            data={
                "type": "kyc_documents_required",
                "screen": "kyc",
            },
        )
