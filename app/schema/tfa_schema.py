from typing import Optional
from pydantic import BaseModel, ConfigDict



# TOTP activation
class TOTPSetupRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_password: str


class TOTPConfirmRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    totp_code: str


class TOTPAuthDisableRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_password: str


class EmailTFAConfirmRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_password: str
    otp: Optional[str] = None
    otp_token: Optional[str] = None


class EmailTFADisableRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    
    user_password: str



class SMSTFASetupRequest(BaseModel):
    passuser_id: str
    access_token: str
    device_id: str
    device_uuid: str


class SMSTFAConfirmRequest(BaseModel):
    passuser_id: str
    otp: str
    otp_token: str


class SMSTFADisableRequest(BaseModel):
    user_password: str
    