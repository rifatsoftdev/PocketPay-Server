# PocketPay-Server/app/integrations/email/smtp_email.py

import smtplib

from email.mime.text import MIMEText

from app.constants import ENV
from app.core.logger import app_logger



class SMTPEmail:
    def __init__(self):
        self.__SMTP_EMAIL_ADDRESS = ENV.SMTP_EMAIL_ADDRESS
        self.__SMTP_EMAIL_PASSWORD = ENV.SMTP_EMAIL_PASSWORD
        self.__SMTP_SERVER = ENV.SMTP_SERVER
        self.__SMTP_PORT = ENV.SMTP_PORT

    def send_email(
        self,
        to_email: str,
        subject: str,
        body: str
    ) -> bool:
        msg = MIMEText(body, 'html')
        msg['Subject'] = subject
        msg['From'] = self.__SMTP_EMAIL_ADDRESS
        msg['To'] = to_email

        try:
            with smtplib.SMTP(self.__SMTP_SERVER, self.__SMTP_PORT) as server:
                server.starttls()
                server.login(self.__SMTP_EMAIL_ADDRESS, self.__SMTP_EMAIL_PASSWORD)
                server.sendmail(self.__SMTP_EMAIL_ADDRESS, to_email, msg.as_string())

            app_logger.info(f"Email sent successfully to {to_email}.")
            
            return True
        
        except Exception as e:
            app_logger.error(e)
            return False

