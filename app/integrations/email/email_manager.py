from app.integrations.email.factory import EmailFactory
# from app.core.config import settings


class EmailManager:

    def __init__(self):
        self.factory = EmailFactory()

    async def send_email(
        self,
        to_email: str,
        subject: str,
        body: str
    ) -> bool:

        provider = "smtp"

        email = self.factory.get_provider(provider)

        return email.send_email(
            to_email=to_email,
            subject=subject,
            body=body
        )


email_manager = EmailManager()