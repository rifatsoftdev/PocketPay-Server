from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict

from app.enums import DeviceTheme


class SettingsUserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    account_id: str

    # General Preferences
    language: str
    theme: DeviceTheme

    # Notifications
    allow_notifications: bool
    allow_transaction_notifications: bool
    allow_security_notifications: bool
    allow_marketing_notifications: bool

    # Privacy
    allow_phone_discovery: bool
    show_profile_to_others: bool

    # Security Preferences
    biometric_enabled: bool
    account_locked: bool

    # Timestamps
    created_at: datetime
    updated_at: datetime