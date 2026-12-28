# PocketPay-Server/app/models/cloudinary_history_table.py

from sqlalchemy import Column, String, DateTime, Integer

from app.core.db.database import Base
from app.utils import TimezoneHelpers



class CloudinaryHistory(Base):
    __tablename__ = "cloudinary_history"

    id = Column(Integer, primary_key=True, autoincrement=True)

    public_id = Column(String, nullable=False)
    secure_url = Column(String, nullable=False)
    file_type = Column(String, nullable=False, default="image")
    
    created_at = Column(DateTime(timezone=True), default=TimezoneHelpers.utcnow)
    
