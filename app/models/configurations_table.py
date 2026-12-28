# PocketPay-Server/app/models/configurations_table.py

from sqlalchemy import (
    Column, String, JSON, DateTime,
    Boolean, Text,
)

from app.core.db.database import Base
from app.utils import TimezoneHelpers



class AppConfigTable(Base):
    __tablename__ = "app_configurations"

    key = Column(
        String(150),
        primary_key=True
    )

    value = Column(
        JSON,
        nullable=False
    )

    description = Column(
        Text,
        nullable=True
    )

    category = Column(
        String(100),
        nullable=False,
        index=True
    )

    value_type = Column(
        String(20),
        nullable=False
    )

    is_public = Column(
        Boolean,
        default=False,
        nullable=False
    )

    is_editable = Column(
        Boolean,
        default=True,
        nullable=False
    )

    is_active = Column(
        Boolean,
        default=True,
        nullable=False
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