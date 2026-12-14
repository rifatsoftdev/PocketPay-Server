
from pydantic import BaseModel, ConfigDict
from typing import Optional
from decimal import Decimal





class BankListOutResponse(BaseModel):        
    bank_id: str
    bank_logo: Optional[str] = None
    bank_name: str
    description: str

    model_config = {
        "from_attributes": True
    }


class PocketToBankRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    user_id: str
    access_token: str
    password: str

    bank_id: str
    bank_account: str
    bank_account_name: Optional[str] = None
    amount: Decimal
    reference: Optional[str] = None


class BankToPocketRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)
    
    user_id: str
    access_token: str
    password: Optional[str] = None

    bank_id: str
    bank_account: str
    bank_account_name: Optional[str] = None
    amount: Decimal
    reference: Optional[str] = None

    
