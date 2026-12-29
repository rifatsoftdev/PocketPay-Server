from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field
from typing import Literal, Optional


class DeveloperRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    app_name: str = Field(min_length=2, max_length=100)
    description: str = Field(min_length=10, max_length=4000)
    website_url: Optional[str] = Field(default=None, max_length=500)
    callback_url: Optional[str] = Field(default=None, max_length=500)
    environment: Literal["test", "live"] = "test"
    scopes: list[str] = Field(default_factory=list, max_length=20)
    user_password: str


class DeveloperPasswordConfirm(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_password: str


class DeveloperAppUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    app_name: Optional[str] = Field(default=None, min_length=2, max_length=100)
    description: Optional[str] = Field(default=None, min_length=10, max_length=4000)
    website_url: Optional[str] = Field(default=None, max_length=500)
    callback_url: Optional[str] = Field(default=None, max_length=500)
    environment: Optional[Literal["test", "live"]] = None
    scopes: Optional[list[str]] = Field(default=None, max_length=20)


class DeveloperReviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    request_status: Literal["approved", "rejected"]
    rejection_reason: Optional[str] = Field(default=None, max_length=2000)


# Payment Request
class PaymentRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", from_attributes=True)

    user_id: str
    api_key: str
    secret_key: str

    user_account: str
    amount: Decimal
    reference: Optional[str] = None


# Devrloper connection
class DevConnectionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: str
    api_key: str
    secret_key: str
