from pydantic import BaseModel, ConfigDict
from typing import List, Optional
from datetime import datetime
from decimal import Decimal

from app.enums import BillCategory


class BillCategoryResponse(BaseModel):
    id: str
    name: str
    icon: Optional[str] = None
    status: str


class BillCategoriesResponse(BaseModel):
    categories: List[BillCategoryResponse]


class PayBillRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_password: str

    category: str
    company_id: str
    bill_account: str
    amount: Decimal
    reference: Optional[str] = None



class BillProviderCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_password: str

    category: BillCategory
    company_name: str
    description: str
    company_logo: Optional[str] = None
    company_api: Optional[str] = None
    company_user_id: Optional[str] = None
    min_amount: Optional[float] = None
    max_amount: Optional[float] = None



class BillProviderResponse(BaseModel):
    category: BillCategory
    company_id: int
    company_logo: Optional[str] = None
    company_name: str
    description: str
    is_gateway: bool
    min_amount: Optional[float]
    max_amount: Optional[float]
    status: str
    created_at: Optional[datetime]
    updated_at: Optional[datetime]

    model_config = {
        "from_attributes": True
    }


class BillHistoryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Optional[str] = None
    created_from: Optional[datetime] = None
    created_to: Optional[datetime] = None
    page: int = 1
    limit: int = 20


class BillTransactionDetailsRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    transaction_id: str


class BillValidateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category: str
    company_id: int
    bill_account: str
    amount: Decimal
