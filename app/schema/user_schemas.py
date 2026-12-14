from pydantic import BaseModel
from typing import Optional


# 
class KYCUpdateRequest(BaseModel):
    user_id: str
    kyc_status: str
    rejection_reason: Optional[str] = None


# 
class KYCRequest(BaseModel):
    document_type: str