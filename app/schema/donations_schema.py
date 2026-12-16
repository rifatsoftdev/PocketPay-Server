from pydantic import BaseModel, ConfigDict
from decimal import Decimal
from typing import Optional





class DonationsRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_password: str
    
    organization_id: int
    amount: Decimal
    reference: Optional[str] = None


class DonationOrgRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    organization_name: str
    description: str
    organization_logo: Optional[str] = None
    organization_api: Optional[str] = None
    min_amount: Optional[Decimal] = None
    max_amount: Optional[Decimal] = None
    meta_data: Optional[dict] = None


class DonationOrgRemoveRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    organization_id: int
    


class DonationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    organization_id: int
    organization_name: str
    organization_logo: Optional[str] = None
    description: str

    min_amount: Optional[Decimal] = None
    max_amount: Optional[Decimal] = None

