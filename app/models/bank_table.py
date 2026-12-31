
from sqlalchemy import (
    Column, Integer, String, JSON,
    DateTime, Boolean, Enum, Index,
)

from sqlalchemy.orm import relationship

from app.core.db.database import Base
from app.enums import ActivityStatus
from app.utils import TimezoneHelpers



class BankTable(Base):
    __tablename__ = "bank_list"

    id = Column(Integer, primary_key=True, autoincrement=True)

    bank_id = Column(
        String(50),
        unique=True,
        nullable=False,
        index=True
    )

    # Basic Information
    bank_name = Column(String(150), nullable=False)
    short_name = Column(String(50), nullable=True)
    bank_logo = Column(String(500), nullable=True)
    description = Column(String, nullable=True)

    # Bank Identification
    swift_code = Column(String(20), nullable=True, index=True)
    routing_number = Column(String(50), nullable=True)

    # Location
    country_code = Column(String(5), nullable=False, index=True)
    country_name = Column(String(100), nullable=False)
    currency_code = Column(String(3), nullable=False)

    # Bank Classification
    bank_type = Column(String(30), nullable=True)

    # Services
    is_gateway = Column(Boolean, default=False, nullable=False)
    supports_transfer = Column(Boolean, default=False, nullable=False)
    supports_deposit = Column(Boolean, default=False, nullable=False)
    supports_withdraw = Column(Boolean, default=False, nullable=False)

    # Integration
    bank_api = Column(String(500), nullable=True)
    meta_data = Column(JSON, nullable=True)

    # Display
    sort_order = Column(Integer, default=0, nullable=False)

    # Status
    status = Column(
        Enum(ActivityStatus),
        default=ActivityStatus.PENDING,
        nullable=False
    )

    is_active = Column(Boolean, default=True, nullable=False)

    # Timestamps
    created_at = Column(
        DateTime(timezone=True),
        default=TimezoneHelpers.utcnow,
        nullable=False
    )

    updated_at = Column(
        DateTime(timezone=True),
        default=TimezoneHelpers.utcnow,
        onupdate=TimezoneHelpers.utcnow
    )


    transactions = relationship(
        "BankTransactionTable",
        back_populates="bank"
    )


