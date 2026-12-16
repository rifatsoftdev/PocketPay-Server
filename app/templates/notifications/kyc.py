
from app.templates.notifications.base import (
    notification_response,
    notification_brand,
)


class KYCNotification:

    @staticmethod
    def submitted():
        return notification_response(
            title=notification_brand("KYC Submitted"),
            body="Your KYC application has been submitted successfully.",
            data={
                "type": "kyc_submitted",
                "screen": "kyc",
            },
        )

    @staticmethod
    def approved():
        return notification_response(
            title=notification_brand("KYC Approved"),
            body="Congratulations! Your identity verification is approved.",
            data={
                "type": "kyc_approved",
                "screen": "kyc",
            },
        )

    @staticmethod
    def rejected(reason: str):
        return notification_response(
            title=notification_brand("KYC Rejected"),
            body=f"Your KYC verification was rejected. Reason: {reason}",
            data={
                "type": "kyc_rejected",
                "screen": "kyc",
            },
        )

    @staticmethod
    def additional_documents():
        return notification_response(
            title=notification_brand("Additional Documents Required"),
            body="Please submit additional documents to complete KYC.",
            data={
                "type": "kyc_documents_required",
                "screen": "kyc",
            },
        )
