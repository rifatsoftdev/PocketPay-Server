from pydantic import BaseModel, Field, ConfigDict
from app.enums import OTPMethod, OTPPurpose



class OTPRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    otp_token: str = Field(min_length=32)

    method: OTPMethod
    purpose: OTPPurpose


class VerifyOTPRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    
    otp_token: str = Field(min_length=32)
    otp: str = Field(min_length=4, max_length=10)

    method: OTPMethod
    purpose: OTPPurpose
