
from app.templates.emails.base import (
    email_response,
    content_wrapper,
    heading,
    paragraph,
    info_box,
    button,
    small_note,
)


class SecurityEmail:

    @staticmethod
    def new_login(
        name: str,
        ip_address: str,
        device_name: str,
        location: str = "Unknown",
        login_time: str = "Unknown",
        security_url: str = "",
    ):
        details = info_box({
            "IP Address": ip_address,
            "Device": device_name,
            "Location": location,
            "Time": login_time,
        })

        content = (
            heading("New Login Detected")
            + paragraph(f"Hello, {name}. A new login to your PocketPay account was detected.")
            + details
            + paragraph("If this was you, you can safely ignore this email.")
            + button("Secure My Account", security_url, "#E53935")
            + small_note(
                "If you do not recognize this activity, change your password "
                "and revoke unfamiliar sessions immediately."
            )
        )

        return email_response(
            "New Login Detected - PocketPay",
            content_wrapper(content),
        )

    @staticmethod
    def new_device(name: str, device_name: str, login_time: str):
        content = (
            heading("New Device Detected")
            + paragraph(f"Hello, {name}. Your PocketPay account was accessed from a new device.")
            + info_box({
                "Device": device_name,
                "Time": login_time,
            })
            + small_note("If this was not you, secure your account immediately.")
        )

        return email_response(
            "New Device Login - PocketPay",
            content_wrapper(content),
        )

    @staticmethod
    def session_revoked(name: str, device_name: str):
        content = (
            heading("Session Revoked")
            + paragraph(f"Hello, {name}. A PocketPay login session has been revoked.")
            + info_box({"Device": device_name})
            + small_note(
                "If you did not perform this action, review your account security."
            )
        )

        return email_response(
            "PocketPay Session Revoked",
            content_wrapper(content),
        )

    @staticmethod
    def all_sessions_revoked(name: str):
        content = (
            heading("All Sessions Logged Out")
            + paragraph(
                f"Hello, {name}. All active sessions of your PocketPay account "
                "have been logged out."
            )
            + small_note("You may need to sign in again on your devices.")
        )

        return email_response(
            "All PocketPay Sessions Logged Out",
            content_wrapper(content),
        )

    @staticmethod
    def suspicious_login(name: str, ip_address: str, device_name: str):
        content = (
            heading("Suspicious Login Attempt")
            + paragraph(
                f"Hello, {name}. We detected a login attempt that may be unusual."
            )
            + info_box({
                "IP Address": ip_address,
                "Device": device_name,
            })
            + small_note(
                "If this was not you, change your password and contact support."
            )
        )

        return email_response(
            "Security Alert - PocketPay",
            content_wrapper(content),
        )

    @staticmethod
    def account_locked(name: str, reason: str = "Security reasons"):
        content = (
            heading("Account Temporarily Locked")
            + paragraph(f"Hello, {name}. Your PocketPay account has been locked.")
            + paragraph(f"Reason: {reason}")
            + small_note("Please contact PocketPay support for assistance.")
        )

        return email_response(
            "PocketPay Account Locked",
            content_wrapper(content),
        )
