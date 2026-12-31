# PocketPay-Server/app/models/donation_table.py

from sqlalchemy import Column, Integer, String, JSON, DateTime, Text, ForeignKey, Enum, Numeric
from sqlalchemy.orm import relationship

from app.core.db.database import Base
from app.enums import ActivityStatus
from app.utils import TimezoneHelpers




class DonationTable(Base):
    __tablename__ = "donation_list"

    organization_id = Column(
        Integer,
        primary_key=True,
        autoincrement=True
    )

    organization_name = Column(
        String(150),
        nullable=False,
        index=True
    )

    organization_logo = Column(
        String(500),
        nullable=True
    )

    organization_api = Column(
        String(500),
        nullable=True
    )

    description = Column(
        Text,
        nullable=False
    )

    min_amount = Column(
        Numeric(18, 2),
        nullable=True
    )

    max_amount = Column(
        Numeric(18, 2),
        nullable=True
    )

    meta_data = Column(
        JSON,
        nullable=True
    )

    status = Column(
        Enum(ActivityStatus),
        default=ActivityStatus.ACTIVE,
        nullable=False,
        index=True
    )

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
