# PocketPay-Server/app/integrations/email/email_manager.py

from app.integrations.email.resend_email import ResendEmail
from app.integrations.email.sendgrid_email import SendGridEmail
from app.integrations.email.smtp_email import SMTPEmail
from app.constants import ENV



class EmailFactory:

    @staticmethod
    def get_provider(provider: str):
        providers = {
            "resend": ResendEmail,
            "sendgrid": SendGridEmail,
            "smtp": SMTPEmail,
        }

        email_class = providers.get(provider.lower())

        if email_class is None:
            raise ValueError("Invalid email provider")

        return email_class()


class EmailManager:

    def __init__(self):
        self.factory = EmailFactory()

    def add_history(self, email_address: str, subject: str, body: str) -> None:
        # Implement logic to save email history to database or log
        pass

    def send_email(
        self,
        email_address: str,
        subject: str,
        body: str
    ) -> bool:

        email = self.factory.get_provider(ENV.EMAIL_PROVIDER)

        return email.send_email(
            to_email=email_address,
            subject=subject,
            body=body
        )


email_manager = EmailManager()
