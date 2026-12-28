# PocketPay-Server/app/models/dev_table.py

from sqlalchemy import Column, String, DateTime, Boolean, ForeignKey, Integer
from sqlalchemy.orm import relationship
from datetime import timedelta

from app.core.db.database import Base
from app.utils import TimezoneHelpers



class DevTable(Base):
    __tablename__ = "developer_list"

    id = Column(Integer, primary_key=True, autoincrement=True)
    
    # Account Reference
    account_id = Column(
        String,
        ForeignKey("user_account.account_id"),
        nullable=False,
        index=True
    )

    # API Credentials
    api_key = Column(String, unique=True, index=True, nullable=False)
    secret_key = Column(String, nullable=False)

    status = Column(Boolean, default=False, nullable=False)

    # Timestamps
    created_at = Column(DateTime(timezone=True), default=TimezoneHelpers.utcnow, nullable=False)

    expires_at = Column(
        DateTime(timezone=True),
        default=lambda: TimezoneHelpers.utcnow() + timedelta(days=90),
        nullable=False
    )

    # Relationship
    user_account = relationship(
        "AccountTable",
        back_populates="developer_credentials"
    )