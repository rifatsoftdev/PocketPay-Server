
from app.templates.sms.base import sms_response, sms_brand


class SecuritySMS:

    @staticmethod
    def new_login(device_name: str):
        return sms_response(
            sms_brand(
                f"New login detected from {device_name}. "
                "If this wasn't you, secure your account immediately."
            )
        )

    @staticmethod
    def new_device(device_name: str):
        return sms_response(
            sms_brand(
                f"Your PocketPay account was accessed from a new device: "
                f"{device_name}. Contact support if unauthorized."
            )
        )

    @staticmethod
    def session_revoked():
        return sms_response(
            sms_brand(
                "A login session has been revoked from your PocketPay account."
            )
        )

    @staticmethod
    def all_sessions_revoked():
        return sms_response(
            sms_brand(
                "All active sessions of your PocketPay account have been logged out."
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
    def account_locked():
        return sms_response(
            sms_brand(
                "Your PocketPay account has been locked. "
                "Contact support for assistance."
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
