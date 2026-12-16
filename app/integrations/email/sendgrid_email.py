
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail

from app.constants import ENV, AnsiColor
from app.core.logger import logger


class SendGridEmail:

    def __init__(self):
        self.sender_email = ENV.SENDGRID_SENDER_EMAIL
        self.api_key = ENV.SENDGRID_API_KEY

        self.client = SendGridAPIClient(self.api_key)

    def send_email(
        self,
        to_email: str,
        subject: str,
        body: str
    ) -> bool:

        try:
            message = Mail(
                from_email=self.sender_email,
                to_emails=to_email,
                subject=subject,
                html_content=body
            )

            response = self.client.send(message)

            if 200 <= response.status_code < 300:
                print(f"{AnsiColor.GREEN}INFO{AnsiColor.RESET}:     Email sent successfully to {to_email}")
                logger.info(f"Email accepted by SendGrid: {response.status_code}")
                return True

            logger.error(f"SendGrid returned status: {response.status_code}")
            return False

        except Exception:
            logger.exception(f"Failed to send email to {to_email}")
            return False

