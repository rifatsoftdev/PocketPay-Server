# PocketPay-Server/app/templates/sms/security.py

from app.templates.sms.base import sms_response, sms_brand



class SecuritySMSTemplates:

    @staticmethod
    def welcome(name: str):
        return sms_response(
            sms_brand(f"Welcome to PocketPay, {name}. Your account is ready to use.")
        )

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
    def password_reset(otp: str, expires_in: int = 5):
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
    def new_login_detected(device_name: str):
        return sms_response(
            sms_brand(
                f"New login detected from {device_name}. "
                "If this wasn't you, secure your account immediately."
            )
        )

    @staticmethod
    def new_device_detected(device_name: str):
        return sms_response(
            sms_brand(
                f"Your PocketPay account was accessed from a new device: "
                f"{device_name}. Contact support if unauthorized."
            )
        )

    @staticmethod
    def suspicious_login():
        return sms_response(
            sms_brand(
                "Suspicious login activity detected on your PocketPay account. "
                "Please secure your account immediately."
            )
        )

    @staticmethod
    def email_changed():
        return sms_response(
            sms_brand(
                "Your registered email address has been changed. "
                "Contact support if unauthorized."
            )
        )

    @staticmethod
    def phone_changed():
        return sms_response(
            sms_brand(
                "Your registered phone number has been changed. "
                "Contact support if unauthorized."
            )
        )

    @staticmethod
    def account_locked():
        return sms_response(
            sms_brand(
                "Your PocketPay account has been locked. "
                "Contact support for assistance."
            )
        )
