# PocketPay-Server/app/models/backup_twofactor_table.py

from sqlalchemy import Column, String, DateTime, ForeignKey, Enum
from sqlalchemy.orm import relationship

from app.core.db.database import Base
from app.enums import TwoFactorType
from app.utils import TimezoneHelpers



class BackupTwoFactorTable(Base):
    __tablename__ = "backup_twofactor_methods"

    account_id = Column(
        String,
        ForeignKey("user_account.account_id"),
        primary_key=True,
        nullable=False
    )

    method_type = Column(
        Enum(TwoFactorType, native_enum=False),
        primary_key=True,
        nullable=False
    )

    email_address = Column(
        String(254),
        unique=True,
        index=True,
        nullable=False
    )
    country_code = Column(
        String(4),
        ForeignKey("country_list.country_code"),
        nullable=True
    )
    phone_number = Column(
        String(14),
        unique=True,
        index=True,
        nullable=True
    )
    secret_key = Column(
        String,
        nullable=True
    )

    created_at = Column(DateTime(timezone=True), default=TimezoneHelpers.utcnow)
    updated_at = Column(
        DateTime(timezone=True),
        default=TimezoneHelpers.utcnow, 
        onupdate=TimezoneHelpers.utcnow
    )

    user_account = relationship(
        "AccountTable",
        back_populates="backup_two_factor_methods"
    )
