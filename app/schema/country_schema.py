from pydantic import BaseModel, ConfigDict
from typing import Any, Dict, Optional




# Country Out
class CountryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    country_id: str
    country_name: str
    country_code: str
    flag_emoji: str
    currency: str
    currency_symbol: str


# new country request
class NewCountryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", from_attributes=True)

    country_id: str
    country_name: str
    country_code: str
    flag_emoji: str
    currency: str
    currency_symbol: str
    

class DisableCountryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    android_id: Optional[str] = None
    android_uuid: Optional[str] = None
    user_password: str
    country_id: str
