from pydantic import BaseModel, ConfigDict
from typing import Optional
from datetime import datetime



class AccountProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    # Account Information
    account_id: str
    email_address: str
    country_code: str
    phone_number: str
    account_number: str

    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

class UserProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    account_id: str
    full_name: str
    profile_image_url: Optional[str] = None
    referral_account: Optional[str] = None
    address: Optional[str] = None


# 
class KYCUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_id: str
    kyc_status: str
    rejection_reason: Optional[str] = None


# 
class KYCRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    document_type: str