from pydantic import BaseModel, ConfigDict, EmailStr, Field
from typing import Optional
from datetime import datetime


# Schemas for Registration
class RegisterRequest(BaseModel):
    # User Information
    full_name: str
    email_address: EmailStr
    phone_number: str
    country_code: str
    user_password: str

    referral_account: Optional[str] = None


class PhoneEmailVeryfication(BaseModel):
    registration_id: str
    phone_otp: str
    email_otp: str


# Schemas for Google Login
class GoogleLoginRequest(BaseModel):
    token_id: str
    

# Schemas for Login Request
class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email_address: Optional[EmailStr] = None
    phone_number: Optional[str] = None
    country_code: Optional[str] = None
    user_password: str


class LoginVerificationRequest(BaseModel):
    otp_token: str
    email_address: str
    otp: str



# Schema for get new access token
class AccessTokenRequest(BaseModel):
    refresh_token: str
    

# Schema for FCM token recive
class FCMTokenRequest(BaseModel):
    fcm_token: str


# Schema for forget password
class ForgetPasswordRequest(BaseModel):
    email_address: Optional[EmailStr] = None
    country_code: Optional[str] = None
    phone_number: Optional[str] = None


# Schema for reset password
class ResetPasswordRequest(BaseModel):
    password_token: str
    new_password: str


# delete account request
class DeleteAccountRequest(BaseModel):
    user_password: str
    reason: str


# cancel delete account
class CancelDeleteAccountRequest(BaseModel):
    user_password: str


# Change Password
class ChangePasswordRequest(BaseModel):
    user_password: str
    new_password: str


# Link Google Account
class LinkGoogleAccountRequest(BaseModel):
    token_id: str
