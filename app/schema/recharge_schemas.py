from decimal import Decimal
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field



class OperatorResponse(BaseModel):
    operator_id: str
    operator_name: str
    country_code: str
    logo_url: Optional[str] = None

    model_config = ConfigDict(
        from_attributes=True
    )


class MobileRechargeRequest(BaseModel):
    user_password: str

    operator_id: str
    phone_number: str = Field(
        min_length=5,
        max_length=20
    )

    amount: Decimal = Field(
        gt=0,
        max_digits=12,
        decimal_places=2
    )

    reference: Optional[str] = Field(
        default=None,
        max_length=100
    )


class OperatorConfigurationRequest(BaseModel):
    provider_name: str = Field(min_length=1, max_length=100)
    api_base_url: str = Field(min_length=1, max_length=500)
    api_endpoint: str = Field(min_length=1, max_length=500)
    http_method: str = Field(default="POST", min_length=1, max_length=10)
    authentication_type: str = Field(min_length=1, max_length=30)
    credentials: Optional[dict[str, Any]] = None
    request_config: Optional[dict[str, Any]] = None
    response_config: Optional[dict[str, Any]] = None
    meta_data: Optional[dict[str, Any]] = None


class NewOperatorRequest(BaseModel):
    user_password: str

    operator_name: str = Field(
        min_length=2,
        max_length=100
    )

    country_code: str = Field(
        min_length=2,
        max_length=4
    )

    logo_url: Optional[str] = Field(
        default=None,
        max_length=500
    )

    configuration: OperatorConfigurationRequest


class UpdateOperatorRequest(NewOperatorRequest):
    operator_id: str


class OperatorDeactivateRequest(BaseModel):
    user_password: str
    operator_id: str


class OperatorActivateRequest(BaseModel):
    user_password: str
    operator_id: str