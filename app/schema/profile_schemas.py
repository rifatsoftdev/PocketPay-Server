from pydantic import BaseModel, ConfigDict
from typing import Optional

from app.enums import BillCategory



class ProfileRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")


class AgentProfileCreateRequest(ProfileRequest):
    agent_name: str
    shop_name: str
    agent_logo_url: Optional[str] = None
    agent_address: Optional[str] = None


class AgentProfileUpdateRequest(ProfileRequest):
    agent_name: Optional[str] = None
    shop_name: Optional[str] = None
    agent_logo_url: Optional[str] = None
    agent_address: Optional[str] = None


class MerchantProfileCreateRequest(ProfileRequest):
    merchant_name: str
    merchant_logo_url: Optional[str] = None
    merchant_address: Optional[str] = None


class MerchantProfileUpdateRequest(ProfileRequest):
    merchant_name: Optional[str] = None
    merchant_logo_url: Optional[str] = None
    merchant_address: Optional[str] = None


class BillProviderProfileCreateRequest(ProfileRequest):
    company_name: str
    description: str
    category: BillCategory
    company_logo: Optional[str] = None
    meta_data: Optional[dict] = None


class BillProviderProfileUpdateRequest(ProfileRequest):
    company_name: Optional[str] = None
    description: Optional[str] = None
    category: Optional[BillCategory] = None
    company_logo: Optional[str] = None
    meta_data: Optional[dict] = None
