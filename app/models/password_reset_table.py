# PocketPay-Server/app/models/password_reset_table.py

from sqlalchemy import (
    Column, Integer, String, DateTime,
    Boolean, ForeignKey
)
from sqlalchemy.orm import relationship

from app.core.db.database import Base
from app.utils import TimezoneHelpers



class ResetPasswordTable(Base):
    __tablename__ = "password_reset"

    id = Column(Integer, primary_key=True, index=True)

    account_id = Column(
        String,
        ForeignKey("user_account.account_id"),
        nullable=False,
        index=True
    )

    password_token = Column(String, nullable=False, unique=True)
    
    device_uuid = Column(String, nullable=True)
    device_name = Column(String, nullable=True)
    device_type = Column(String, nullable=True)
    platform = Column(String, nullable=True)

    is_used = Column(Boolean, nullable=False, default=False)

    created_at = Column(DateTime(timezone=True), default=TimezoneHelpers.utcnow)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    used_at = Column(DateTime(timezone=True), nullable=True)

    user_account = relationship(
        "AccountTable",
        back_populates="password_resets"
    )