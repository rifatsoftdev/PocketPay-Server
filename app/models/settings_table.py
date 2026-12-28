# PocketPay-Server/app/models/settings_table.py

from sqlalchemy import Column, String, DateTime, Boolean, ForeignKey, Enum
from sqlalchemy.orm import relationship

from app.core.db.database import Base
from app.enums import DeviceTheme
from app.utils import TimezoneHelpers



class SettingsTable(Base):
    __tablename__ = "user_settings"

    account_id = Column(
        String,
        ForeignKey("user_account.account_id"),
        primary_key=True
    )

    # General Preferences
    language = Column(String(10), default="en", nullable=False)
    theme = Column(Enum(DeviceTheme), default=DeviceTheme.SYSTEM, nullable=False)

    # Notifications
    allow_notifications = Column(Boolean, default=True, nullable=False)
    allow_transaction_notifications = Column(Boolean, default=True, nullable=False)
    allow_security_notifications = Column(Boolean, default=True, nullable=False)
    allow_marketing_notifications = Column(Boolean, default=False, nullable=False)

    # Privacy
    allow_phone_discovery = Column(Boolean, default=True, nullable=False)
    show_profile_to_others = Column(Boolean, default=True, nullable=False)

    # Security Preferences
    biometric_enabled = Column(Boolean, default=False, nullable=False)
    account_locked = Column(Boolean, default=False, nullable=False)

    # Timestamps
    created_at = Column(
        DateTime(timezone=True),
        default=TimezoneHelpers.utcnow,
        nullable=False
    )
    updated_at = Column(
        DateTime(timezone=True),
        default=TimezoneHelpers.utcnow,
        onupdate=TimezoneHelpers.utcnow,
        nullable=False
    )

    # Relationship
    user_account = relationship(
        "AccountTable",
        back_populates="settings"
    )
