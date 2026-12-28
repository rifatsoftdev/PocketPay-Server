# PocketPay-Server/app/models/mobile_operator_table.py

from sqlalchemy import Column, Integer, String, Enum, ForeignKey, DateTime, JSON
from sqlalchemy.orm import relationship

from app.core.db.database import Base
from app.enums import ActivityStatus
from app.utils import TimezoneHelpers



class MobileOperatorTable(Base):
    __tablename__ = "mobile_operator"

    operator_id = Column(String, primary_key=True, nullable=False, unique=True)

    operator_name = Column(String, nullable=False)

    country_code = Column(
        String(4),
        ForeignKey("country_list.country_code"),
        nullable=False,
        unique=False
    )

    logo_url = Column(String, nullable=False)
    status = Column(Enum(ActivityStatus), default=ActivityStatus.PENDING, nullable=False)
    operator_api = Column(String, nullable=True)

    meta_data = Column(JSON, nullable=True)

    created_at = Column(DateTime(timezone=True), default=TimezoneHelpers.utcnow)
    updated_at = Column(DateTime(timezone=True), default=TimezoneHelpers.utcnow, onupdate=TimezoneHelpers.utcnow)
    
    country = relationship("CountryTable", backref="operators")
