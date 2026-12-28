# PocketPay-Server/app/integrations/email/sendgrid_email.py

from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail

from app.constants import ENV
from app.core.logger import app_logger



class SendGridEmail:

    def __init__(self):
        self.__sender_email = ENV.SENDGRID_SENDER_EMAIL
        self.__api_key = ENV.SENDGRID_API_KEY

        self.client = SendGridAPIClient(self.__api_key)

    def send_email(
        self,
        to_email: str,
        subject: str,
        body: str
    ) -> bool:

        try:
            message = Mail(
                from_email=self.__sender_email,
                to_emails=to_email,
                subject=subject,
                html_content=body
            )

            response = self.client.send(message)

            if 200 <= response.status_code < 300:
                app_logger.info(f"Email sent successfully to {to_email}. Email accepted by SendGrid: {response.status_code}")
                return True

            app_logger.error(f"SendGrid returned status: {response.status_code}")
            return False

        except Exception:
            app_logger.exception(f"Failed to send email to {to_email}")
            return False

