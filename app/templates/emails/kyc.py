# PocketPay-Server/app/templates/emails/kyc.py

from app.templates.emails.base import (
    email_response, content_wrapper, heading,
    paragraph, info_box, button, small_note,
)



class KYCEmailTemplates:

    @staticmethod
    def kyc_submitted(name: str, reference_id: str):
        content = (
            heading("KYC Submitted Successfully")
            + paragraph(
                f"Hello, {name}. We have successfully received your KYC application."
            )
            + info_box({
                "Reference ID": reference_id,
                "Status": "Under Review",
            })
            + small_note(
                "We will notify you once your verification is completed."
            )
        )

        return email_response(
            "KYC Application Submitted - PocketPay",
            content_wrapper(content),
        )

    @staticmethod
    def kyc_under_review(name: str, reference_id: str):
        content = (
            heading("KYC Under Review")
            + paragraph(
                f"Hello, {name}. Your KYC application is currently being reviewed."
            )
            + info_box({
                "Reference ID": reference_id,
                "Status": "Under Review",
            })
        )

        return email_response(
            "KYC Under Review - PocketPay",
            content_wrapper(content),
        )

    @staticmethod
    def kyc_approved(name: str, reference_id: str, dashboard_url: str = ""):
        content = (
            heading("KYC Approved!")
            + paragraph(
                f"Congratulations, {name}. Your identity verification "
                "has been approved."
            )
            + info_box({
                "Reference ID": reference_id,
                "Status": "Approved",
            })
            + button("Go to PocketPay", dashboard_url)
            + small_note("Thank you for completing your verification.")
        )

        return email_response(
            "KYC Approved - PocketPay",
            content_wrapper(content),
        )

    @staticmethod
    def kyc_rejected(
        name: str,
        reference_id: str,
        reason: str,
        resubmit_url: str = "",
    ):
        content = (
            heading("KYC Verification Unsuccessful")
            + paragraph(
                f"Hello, {name}. Unfortunately, your KYC application "
                "could not be approved."
            )
            + info_box({
                "Reference ID": reference_id,
                "Status": "Rejected",
                "Reason": reason,
            })
            + button("Resubmit Documents", resubmit_url)
            + small_note(
                "Please review the rejection reason before submitting again."
            )
        )

        return email_response(
            "KYC Verification Update - PocketPay",
            content_wrapper(content),
        )

    @staticmethod
    def kyc_additional_documents(
        name: str,
        reference_id: str,
        message: str,
        upload_url: str,
    ):
        content = (
            heading("Additional Documents Required")
            + paragraph(
                f"Hello, {name}. We need some additional information "
                "to complete your KYC verification."
            )
            + info_box({
                "Reference ID": reference_id,
                "Required Information": message,
            })
            + button("Upload Documents", upload_url)
        )

        return email_response(
            "Additional Documents Required - PocketPay",
            content_wrapper(content),
        )

