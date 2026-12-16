
import resend

from app.constants import ENV, AnsiColor
from app.core.logger import logger


class ResendEmail:
    def __init__(self):
        self.sender_email = ENV.RESEND_SENDER_EMAIL
        self.api_key = ENV.RESEND_API_KEY
        resend.api_key = self.api_key

    def send_email(
        self,
        to_email: str,
        subject: str,
        body: str
    ) -> bool:

        try:
            result = resend.Emails.send({
                "from": self.sender_email,
                "to": [to_email],
                "subject": subject,
                "html": body
            })

            email_id = result.get("id") if isinstance(result, dict) else getattr(result, "id", None)

            if not email_id:
                logger.error("Email sending failed: No email ID returned")
                return False

            print(f"{AnsiColor.GREEN}INFO{AnsiColor.RESET}:     Email sent successfully to {to_email}")
            logger.info(f"Email sent successfully. ID: {email_id}")
            return True

        except Exception:
            logger.exception(f"Failed to send email to {to_email}")
            return False

