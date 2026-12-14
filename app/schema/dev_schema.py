from pydantic import BaseModel, ConfigDict
from decimal import Decimal
from typing import Optional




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
