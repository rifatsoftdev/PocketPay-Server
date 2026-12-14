import smtplib
from email.mime.text import MIMEText

from app.constants import AnsiColor, ENV




class SMTPEmail:
    def __init__(self):
        self.EMAIL_ADDRESS = ENV.EMAIL_ADDRESS
        self.EMAIL_PASSWORD = ENV.EMAIL_PASSWORD
        self.SMTP_SERVER = ENV.SMTP_SERVER
        self.SMTP_PORT = ENV.SMTP_PORT

        # print(f"{self.EMAIL_ADDRESS} {self.EMAIL_PASSWORD} {self.SMTP_SERVER} {self.SMTP_PORT}")

    # Send OTP via Email
    def send_email(
        self,
        to_email: str,
        subject: str,
        body: str
    ) -> bool:
        msg = MIMEText(body, 'html')
        msg['Subject'] = subject
        msg['From'] = self.EMAIL_ADDRESS
        msg['To'] = to_email

        try:
            with smtplib.SMTP(self.SMTP_SERVER, self.SMTP_PORT) as server:
                server.starttls()
                server.login(self.EMAIL_ADDRESS, self.EMAIL_PASSWORD)
                server.sendmail(self.EMAIL_ADDRESS, to_email, msg.as_string())
                
            return True
        
        except Exception as e:
            print(f"{AnsiColor.RED}INFO{AnsiColor.RESET}:     {e}")
            return False