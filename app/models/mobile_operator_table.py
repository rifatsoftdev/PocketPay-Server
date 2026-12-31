from sqlalchemy import Column, Boolean, String, Enum, ForeignKey, DateTime, JSON
from sqlalchemy.orm import relationship

from app.core.db.database import Base
from app.enums import ActivityStatus
from app.utils import TimezoneHelpers




class MobileOperatorTable(Base):
    __tablename__ = "mobile_operator"

    operator_id = Column(
        String(20),
        primary_key=True,
        nullable=False
    )

    operator_name = Column(
        String(100),
        nullable=False
    )

    country_code = Column(
        String(4),
        ForeignKey("country_list.country_code"),
        nullable=False,
        index=True
    )

    logo_url = Column(
        String(500),
        nullable=True
    )

    status = Column(
        Enum(ActivityStatus),
        default=ActivityStatus.PENDING,
        nullable=False,
        index=True
    )

    meta_data = Column(
        JSON,
        nullable=True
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

    country = relationship(
        "CountryTable",
        backref="operators"
    )

    configurations = relationship(
        "MobileOperatorConfigurationTable",
        back_populates="operator",
        cascade="all, delete-orphan"
    )


class MobileOperatorConfigurationTable(Base):
    __tablename__ = "mobile_operator_configuration"

    config_id = Column(
        String(36),
        primary_key=True,
        nullable=False
    )

    operator_id = Column(
        String(20),
        ForeignKey("mobile_operator.operator_id"),
        nullable=False,
        index=True
    )

    provider_name = Column(
        String(100),
        nullable=False
    )

    api_base_url = Column(
        String(500),
        nullable=False
    )

    api_endpoint = Column(
        String(500),
        nullable=False
    )

    http_method = Column(
        String(10),
        default="POST",
        nullable=False
    )

    authentication_type = Column(
        String(30),
        nullable=False
    )

    credentials = Column(
        JSON,
        nullable=True
    )

    request_config = Column(
        JSON,
        nullable=True
    )

    response_config = Column(
        JSON,
        nullable=True
    )

    is_primary = Column(
        Boolean,
        default=False,
        nullable=False
    )

    status = Column(
        Enum(ActivityStatus),
        default=ActivityStatus.PENDING,
        nullable=False,
        index=True
    )

    meta_data = Column(
        JSON,
        nullable=True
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

    operator = relationship(
        "MobileOperatorTable",
        back_populates="configurations"
    )


