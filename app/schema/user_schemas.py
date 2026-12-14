from pydantic import BaseModel, ConfigDict
from typing import Optional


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