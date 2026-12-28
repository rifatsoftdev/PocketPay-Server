# PocketPay-Server/app/models/education_institute_table.py

from sqlalchemy import Column, DateTime, Enum, Integer, JSON, Numeric, String

from app.core.db.database import Base
from app.enums import ActivityStatus
from app.utils import TimezoneHelpers



class EducationInstituteTable(Base):
    __tablename__ = "education_institutes"

    institute_id = Column(Integer, primary_key=True, autoincrement=True)
    institute_code = Column(String(50), unique=True, nullable=False, index=True)
    institute_name = Column(String(200), nullable=False, index=True)
    institute_type = Column(String(50), nullable=True)
    logo_url = Column(String, nullable=True)
    description = Column(String, nullable=False, default="")
    min_amount = Column(Numeric(18, 2), nullable=True)
    max_amount = Column(Numeric(18, 2), nullable=True)
    meta_data = Column(JSON, nullable=True)
    status = Column(Enum(ActivityStatus), default=ActivityStatus.ACTIVE, nullable=False)
    created_at = Column(DateTime(timezone=True), default=TimezoneHelpers.utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), onupdate=TimezoneHelpers.utcnow)

