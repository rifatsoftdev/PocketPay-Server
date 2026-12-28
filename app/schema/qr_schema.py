from decimal import Decimal
from typing import Annotated, Literal, Optional, Union

from pydantic import BaseModel, ConfigDict, EmailStr, Field



# Schema for QR request
class QRRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email_address: EmailStr


class AgentQRRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["agent"]
    version: Literal[1] = 1
    agent_id: str = Field(min_length=1, max_length=100)
    operations: list[Literal["cash_out"]] = Field(min_length=1)


class MerchantQRRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["merchant"]
    version: Literal[1] = 1
    merchant_id: str = Field(min_length=1, max_length=100)
    store_id: str = Field(min_length=1, max_length=100)
    terminal_id: str = Field(min_length=1, max_length=100)
    amount: Optional[Decimal] = Field(default=None, gt=0, max_digits=12, decimal_places=2)


class BillerQRRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["biller"]
    version: Literal[1] = 1
    biller_id: str = Field(min_length=1, max_length=100)
    customer_id: str = ""
    service_type: str = Field(min_length=1, max_length=50)
    customer_reference: str = Field(min_length=1, max_length=100)
    amount: Optional[Decimal] = Field(default=None, gt=0, max_digits=12, decimal_places=2)


class DonationQRRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["donation"]
    version: Literal[1] = 1
    campaign_id: str = Field(min_length=1, max_length=100)
    organization_id: str = Field(min_length=1, max_length=100)
    amount: Optional[Decimal] = Field(default=None, gt=0, max_digits=12, decimal_places=2)


class SubscriptionQRRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["subscription"]
    version: Literal[1] = 1
    subscription_id: str = Field(min_length=1, max_length=100)
    merchant_id: str = Field(min_length=1, max_length=100)
    plan_id: str = Field(min_length=1, max_length=100)


TypedQRRequest = Annotated[
    Union[
        AgentQRRequest,
        MerchantQRRequest,
        BillerQRRequest,
        DonationQRRequest,
        SubscriptionQRRequest,
    ],
    Field(discriminator="type"),
]
