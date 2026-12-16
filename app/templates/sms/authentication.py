
from app.templates.sms.base import sms_response, sms_brand


class AuthenticationSMS:

    @staticmethod
    def verification_otp(otp: str, expires_in: int = 5):
        return sms_response(
            sms_brand(
                f"Your verification code is {otp}. "
                f"Valid for {expires_in} minutes. "
                "Do not share this code with anyone."
            )
        )

    @staticmethod
    def password_reset_otp(otp: str, expires_in: int = 5):
        return sms_response(
            sms_brand(
                f"Your password reset code is {otp}. "
                f"Valid for {expires_in} minutes. "
                "Do not share this code."
            )
        )

    @staticmethod
    def password_changed():
        return sms_response(
            sms_brand(
                "Your password has been changed successfully. "
                "If this wasn't you, contact support immediately."
            )
        )

    @staticmethod
    def account_registered():
        return sms_response(
            sms_brand(
                "Your account has been created successfully. "
                "Welcome to PocketPay!"
            )
        )
