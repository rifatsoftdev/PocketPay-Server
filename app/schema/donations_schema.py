from pydantic import BaseModel, ConfigDict
from decimal import Decimal
from typing import Optional





class DonationsRequest(BaseModel):
    user_password: str
    
    organization_id: int
    amount: Decimal
    refarence: Optional[str] = None


class DonationOrgRequest(BaseModel):
    organization_name: str
    description: str
    organization_logo: Optional[str] = None
    organization_api: Optional[str] = None
    min_amount: Optional[Decimal] = None
    max_amount: Optional[Decimal] = None
    meta_data: Optional[dict] = None


class DonationOrgRemoveRequest(BaseModel):
    organization_id: int
    


class DonationOut(BaseModel):
    organization_id: int
    organization_name: str
    organization_logo: str
    description: str

    min_amount: Decimal
    max_amount: Decimal

    model_config = ConfigDict(from_attributes=True)
