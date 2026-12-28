# PocketPay-Server/app/integrations/email/resend_email.py

import resend

from app.constants import ENV, AnsiColor
from app.core.logger import app_logger



class ResendEmail:
    def __init__(self):
        self.__sender_email = ENV.RESEND_SENDER_EMAIL
        self.__api_key = ENV.RESEND_API_KEY
        resend.api_key = self.__api_key

    def send_email(
        self,
        to_email: str,
        subject: str,
        body: str
    ) -> bool:

        try:
            result = resend.Emails.send({
                "from": self.__sender_email,
                "to": [to_email],
                "subject": subject,
                "html": body
            })

            email_id = result.get("id") if isinstance(result, dict) else getattr(result, "id", None)

            if not email_id:
                app_logger.error("Email sending failed: No email ID returned")
                return False

            app_logger.info(f"Email sent successfully to {to_email}. ID: {email_id}")
            return True

        except Exception:
            app_logger.exception(f"Failed to send email to {to_email}")
            return False

