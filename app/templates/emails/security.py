# PocketPay-Server/app/templates/emails/security.py

from app.templates.emails.base import (
    email_response, content_wrapper, heading,
    paragraph, info_box, button, small_note, escape
)



class SecurityEmailTemplates:

    @staticmethod
    def welcome(name: str, dashboard_url: str = ""):
        content = (
            heading(f"Welcome, {name}!")
            + paragraph(
                "Thank you for joining PocketPay. "
                "We are excited to have you on board."
            )
            + paragraph(
                "Your account is ready. Start enjoying "
                "simple and secure digital payments."
            )
            + button("Get Started", dashboard_url)
            + small_note("Thank you for choosing PocketPay.")
        )

        return email_response("Welcome to PocketPay!", content_wrapper(content))

    @staticmethod
    def verification_otp(name: str, otp: str, expires_in: int = 5):
        content = f"""
        {heading("Verify Your Email Address")}
        {paragraph(f"Hello, {name}. Use the following code to verify your email address.")}

        <div style="text-align:center;margin:30px 0;">
          <span style="font-size:36px;font-weight:bold;color:#1E88E5;
                       padding:15px 30px;border:2px dashed #1E88E5;
                       border-radius:8px;letter-spacing:8px;">
            {escape(otp)}
          </span>
        </div>

        {paragraph(f"This verification code expires in {expires_in} minutes.")}
        {small_note("If you did not request this code, please ignore this email.")}
        """

        return email_response(
            "Your PocketPay Verification Code",
            content_wrapper(content),
        )

    @staticmethod
    def password_reset(name: str, reset_url: str, expires_in: int = 15):
        content = (
            heading("Reset Your Password")
            + paragraph(
                f"Hello, {name}. We received a request to reset your PocketPay password."
            )
            + button("Reset Password", reset_url)
            + paragraph(
                f"This password reset link expires in {expires_in} minutes."
            )
            + small_note(
                "If you did not request this reset, ignore this email. "
                "Your password will remain unchanged."
            )
        )

        return email_response(
            "Reset Your PocketPay Password",
            content_wrapper(content),
        )

    @staticmethod
    def password_changed(name: str):
        content = (
            heading("Password Changed Successfully")
            + paragraph(
                f"Hello, {name}. Your PocketPay password has been changed successfully."
            )
            + small_note(
                "If you did not make this change, contact our support team immediately."
            )
        )

        return email_response(
            "Your Password Has Been Changed",
            content_wrapper(content),
        )

    @staticmethod
    def new_login_detected(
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
    def new_device_detected(name: str, device_name: str, login_time: str):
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
    def email_changed(name: str, new_email: str):
        content = (
            heading("Email Address Updated")
            + paragraph(f"Hello, {name}. Your account email address was changed.")
            + paragraph(f"New email address: {new_email}")
            + small_note(
                "If you did not authorize this change, contact support immediately."
            )
        )

        return email_response(
            "PocketPay Email Address Changed",
            content_wrapper(content),
        )

    @staticmethod
    def phone_changed():
        content = (
            heading("Phone Number Updated")
            + paragraph("Your PocketPay account phone number was changed.")
            + small_note("If you did not authorize this change, contact support immediately.")
        )
        return email_response("PocketPay Phone Number Changed", content_wrapper(content))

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
