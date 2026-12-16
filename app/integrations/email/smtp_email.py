import smtplib
from email.mime.text import MIMEText

from app.constants import AnsiColor, ENV


class SMTPEmail:
    def __init__(self):
        self.SMTP_EMAIL_ADDRESS = ENV.SMTP_EMAIL_ADDRESS
        self.SMTP_EMAIL_PASSWORD = ENV.SMTP_EMAIL_PASSWORD
        self.SMTP_SERVER = ENV.SMTP_SERVER
        self.SMTP_PORT = ENV.SMTP_PORT

    def send_email(
        self,
        to_email: str,
        subject: str,
        body: str
    ) -> bool:
        msg = MIMEText(body, 'html')
        msg['Subject'] = subject
        msg['From'] = self.SMTP_EMAIL_ADDRESS
        msg['To'] = to_email

        try:
            with smtplib.SMTP(self.SMTP_SERVER, self.SMTP_PORT) as server:
                server.starttls()
                server.login(self.SMTP_EMAIL_ADDRESS, self.SMTP_EMAIL_PASSWORD)
                server.sendmail(self.SMTP_EMAIL_ADDRESS, to_email, msg.as_string())

            print(f"{AnsiColor.GREEN}INFO{AnsiColor.RESET}:     Email sent successfully to {to_email}")
            return True
        
        except Exception as e:
            print(f"{AnsiColor.RED}INFO{AnsiColor.RESET}:     {e}")
            return False

