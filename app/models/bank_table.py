# PocketPay-Server/app/models/bank_table.py

from sqlalchemy import Column, Integer, String, JSON, DateTime, Boolean, ForeignKey, Enum, Numeric
from sqlalchemy.orm import relationship

from app.core.db.database import Base
from app.enums import BillCategory, ActivityStatus
from app.utils import TimezoneHelpers



class BankTable(Base):
    __tablename__ = "bank_list"

    id = Column(Integer, autoincrement=True, index=True)
    
    bank_id = Column(
        String,
        primary_key=True,
        unique=True,
        nullable=False
    )
    
    bank_logo = Column(String, nullable=True)
    bank_name = Column(String, nullable=False)
    bank_api = Column(String, nullable=True)
    description = Column(String, nullable=False)
    is_gateway = Column(Boolean, default=False)

    country_code = Column(String, nullable=False)
    country_name = Column(String, nullable=False)
    meta_data = Column(JSON, nullable=True)

    status = Column(Enum(ActivityStatus), default=ActivityStatus.PENDING, nullable=False)
    
    created_at = Column(DateTime(timezone=True), default=TimezoneHelpers.utcnow)
    updated_at = Column(DateTime(timezone=True), onupdate=TimezoneHelpers.utcnow)

