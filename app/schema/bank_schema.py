from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field
from typing import Optional



class BankListOutResponse(BaseModel):        
    bank_id: str
    bank_logo: Optional[str] = None
    bank_name: str
    description: Optional[str] = None

    model_config = {
        "from_attributes": True
    }


class PocketToBankRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    # The Authorization header is authoritative; these optional legacy fields
    # are accepted only for compatibility with existing clients.
    user_id: Optional[str] = None
    access_token: Optional[str] = None
    password: str = Field(min_length=1)

    bank_id: str = Field(min_length=1, max_length=50)
    bank_account: str = Field(min_length=1, max_length=100)
    bank_account_name: Optional[str] = Field(default=None, max_length=150)
    amount: Decimal = Field(gt=0)
    reference: Optional[str] = Field(default=None, max_length=200)


class BankToPocketRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    user_id: Optional[str] = None
    access_token: Optional[str] = None
    password: str = Field(min_length=1)

    bank_id: str = Field(min_length=1, max_length=50)
    bank_account: str = Field(min_length=1, max_length=100)
    bank_account_name: Optional[str] = Field(default=None, max_length=150)
    amount: Decimal = Field(gt=0)
    reference: str = Field(min_length=1, max_length=200)


class BankCreateRequest(BaseModel):
    """Fields an admin can use to register a bank."""

    model_config = ConfigDict(extra="forbid")

    bank_name: str = Field(min_length=1, max_length=150)
    country_code: str = Field(min_length=1, max_length=5)
    country_name: str = Field(min_length=1, max_length=100)
    currency_code: str = Field(min_length=3, max_length=3)
    short_name: Optional[str] = Field(default=None, max_length=50)
    bank_logo: Optional[str] = Field(default=None, max_length=500)
    description: Optional[str] = None
    swift_code: Optional[str] = Field(default=None, max_length=20)
    routing_number: Optional[str] = Field(default=None, max_length=50)
    bank_type: Optional[str] = Field(default=None, max_length=30)
    is_gateway: bool = False
    supports_transfer: bool = False
    supports_deposit: bool = False
    supports_withdraw: bool = False
    bank_api: Optional[str] = Field(default=None, max_length=500)
    meta_data: Optional[dict] = None
    sort_order: int = 0


class BankUpdateRequest(BaseModel):
    """Partial bank fields an admin can edit."""

    model_config = ConfigDict(extra="forbid")

    bank_name: Optional[str] = Field(default=None, min_length=1, max_length=150)
    short_name: Optional[str] = Field(default=None, max_length=50)
    bank_logo: Optional[str] = Field(default=None, max_length=500)
    description: Optional[str] = None
    swift_code: Optional[str] = Field(default=None, max_length=20)
    routing_number: Optional[str] = Field(default=None, max_length=50)
    country_code: Optional[str] = Field(default=None, min_length=1, max_length=5)
    country_name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    currency_code: Optional[str] = Field(default=None, min_length=3, max_length=3)
    bank_type: Optional[str] = Field(default=None, max_length=30)
    is_gateway: Optional[bool] = None
    supports_transfer: Optional[bool] = None
    supports_deposit: Optional[bool] = None
    supports_withdraw: Optional[bool] = None
    bank_api: Optional[str] = Field(default=None, max_length=500)
    meta_data: Optional[dict] = None
    sort_order: Optional[int] = None


class BankStatusRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    is_active: bool


class BankTransactionReviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    is_approved: bool

    
