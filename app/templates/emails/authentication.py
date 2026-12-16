
from app.templates.emails.base import (
    email_response,
    content_wrapper,
    heading,
    paragraph,
    button,
    small_note,
    escape,
)


class AuthenticationEmail:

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
