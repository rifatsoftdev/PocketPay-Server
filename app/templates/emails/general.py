# PocketPay-Server/app/templates/emails/general.py

from app.templates.emails.base import (
    email_response, content_wrapper, heading,
    paragraph, button, small_note,
)



class GeneralEmailTemplates:

    @staticmethod
    def general_notification(
        name: str,
        title: str,
        message: str,
        button_text: str = "",
        button_url: str = "",
    ):
        content = (
            heading(f"Hello, {name}")
            + heading(title)
            + paragraph(message)
            + button(button_text, button_url)
            + small_note(
                "This is an automated notification from PocketPay. "
                "Please do not reply directly to this email."
            )
        )

        return email_response(
            title,
            content_wrapper(content),
        )

    @staticmethod
    def account_deletion_requested(name: str, request_id: str):
        content = (
            heading("Account Deletion Requested")
            + paragraph(
                f"Hello, {name}. We have received your account deletion request."
            )
            + paragraph(
                f"Your request reference ID is {request_id}."
            )
            + small_note(
                "If you did not make this request, contact support immediately."
            )
        )

        return email_response(
            "PocketPay Account Deletion Request",
            content_wrapper(content),
        )

    @staticmethod
    def account_deleted(name: str):
        content = (
            heading("Account Deleted")
            + paragraph(
                f"Hello, {name}. Your PocketPay account deletion process "
                "has been completed."
            )
            + small_note(
                "Thank you for being a part of PocketPay."
            )
        )

        return email_response(
            "PocketPay Account Deleted",
            content_wrapper(content),
        )

    @staticmethod
    def account_reactivated(name: str):
        content = (
            heading("Account Reactivated")
            + paragraph(
                f"Hello, {name}. Your PocketPay account has been reactivated."
            )
            + small_note(
                "You can now sign in and access the available services."
            )
        )

        return email_response(
            "PocketPay Account Reactivated",
            content_wrapper(content),
        )

    @staticmethod
    def terms_updated(name: str, version: str, policy_url: str):
        content = (
            heading("Terms and Conditions Updated")
            + paragraph(
                f"Hello, {name}. Our Terms and Conditions have been updated."
            )
            + paragraph(f"New policy version: {version}")
            + button("View Updated Terms", policy_url)
        )

        return email_response(
            "PocketPay Terms and Conditions Updated",
            content_wrapper(content),
        )

    @staticmethod
    def privacy_policy_updated(name: str, version: str, policy_url: str):
        content = (
            heading("Privacy Policy Updated")
            + paragraph(
                f"Hello, {name}. Our Privacy Policy has been updated."
            )
            + paragraph(f"New policy version: {version}")
            + button("View Privacy Policy", policy_url)
        )

        return email_response(
            "PocketPay Privacy Policy Updated",
            content_wrapper(content),
        )

