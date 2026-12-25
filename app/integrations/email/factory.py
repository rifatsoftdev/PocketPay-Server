from app.integrations.email.resend_email import ResendEmail
from app.integrations.email.sendgrid_email import SendGridEmail
from app.integrations.email.smtp_email import SMTPEmail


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