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


class SettingsUserUpdateRequest(BaseModel):
    """Partial update for preferences editable by the signed-in user."""

    language: Optional[str] = None
    theme: Optional[DeviceTheme] = None

    allow_notifications: Optional[bool] = None
    allow_transaction_notifications: Optional[bool] = None
    allow_security_notifications: Optional[bool] = None
    allow_marketing_notifications: Optional[bool] = None

    allow_phone_discovery: Optional[bool] = None
    show_profile_to_others: Optional[bool] = None

    biometric_enabled: Optional[bool] = None
