from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict



class SessionUserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    account_id: Optional[str] = None

    device_uuid: Optional[str] = None
    device_name: Optional[str] = None
    device_type: Optional[str] = None
    platform: Optional[str] = None

    last_ip_address: Optional[str] = None

    otp_verified: bool
    is_login: bool

    last_seen_at: Optional[datetime] = None
    login_at: Optional[datetime] = None
    logout_at: Optional[datetime] = None