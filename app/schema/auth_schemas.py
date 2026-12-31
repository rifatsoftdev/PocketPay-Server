from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator
from typing import Optional



# Schemas for Registration
class RegisterRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    full_name: str
    email_address: EmailStr
    phone_number: str
    country_code: str
    user_password: str

    referral_account: Optional[str] = None


class PhoneEmailVerificationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    
    registration_id: str
    phone_otp: str
    email_otp: str


class RegistrationOTPResendRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    registration_id: str
    channel: str  # email or sms


# Schemas for Google Login
class GoogleLoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    
    token_id: str
    

# Schemas for Login Request
class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email_address: Optional[EmailStr] = None
    phone_number: Optional[str] = None
    country_code: Optional[str] = None
    user_password: str

    @model_validator(mode="after")
    def validate_login_credentials(self):
        if self.email_address:
            if self.phone_number or self.country_code:
                raise ValueError("Provide either email address or phone number, not both.")

        elif self.phone_number:
            if not self.country_code:
                raise ValueError("Country code is required when using phone number.")

        else:
            raise ValueError("Either email address or phone number is required.")

        return self


class LoginVerificationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    otp_token: str
    email_address: str
    otp: str


class LoginOTPResendRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    otp_token: str


class ChangeEmailRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    new_email_address: EmailStr
    user_password: str


class ChangePhoneRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    country_code: str
    phone_number: str
    user_password: str


class VerifyContactChangeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    otp: str = Field(min_length=6, max_length=6)



# Schema for get new access token
class AccessTokenRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    
    refresh_token: str
    

# Schema for FCM token recive
class FCMTokenRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    
    fcm_token: str


# Schema for forget password
class ForgetPasswordRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    
    email_address: Optional[EmailStr] = None
    country_code: Optional[str] = None
    phone_number: Optional[str] = None

    @model_validator(mode="after")
    def validate_login_credentials(self):
        if self.email_address:
            if self.phone_number or self.country_code:
                raise ValueError("Provide either email address or phone number, not both.")

        elif self.phone_number:
            if not self.country_code:
                raise ValueError("Country code is required when using phone number.")

        else:
            raise ValueError("Either email address or phone number is required.")

        return self


# Schema for reset password
class ResetPasswordRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    
    password_token: str
    new_password: str


# delete account request
class DeleteAccountRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    
    user_password: str
    reason: str


# cancel delete account
class CancelDeleteAccountRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    
    user_password: str


# Change Password
class ChangePasswordRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    
    user_password: str
    new_password: str


# Link Google Account
class LinkGoogleAccountRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    
    token_id: str
