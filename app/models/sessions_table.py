# PocketPay-Server/app/models/sessions_table.py

from sqlalchemy import (
    Column, Integer, String, DateTime, Boolean, ForeignKey
)
from sqlalchemy.orm import relationship

from app.core.db.database import Base
from app.utils import TimezoneHelpers



class SessionTable(Base):
    __tablename__ = "user_sessions"

    session_id = Column(String, primary_key=True, unique=True, index=True, nullable=False)

    account_id = Column(
        String,
        ForeignKey("user_account.account_id"),
        nullable=True,
        index=True
    )
    admin_id = Column(
        String,
        ForeignKey("admin_list.admin_id"),
        nullable=True,
        index=True
    )

    # access_token_hash = Column(String, nullable=True)
    # refresh_token_hash = Column(String, nullable=True)
    fcm_token = Column(String, nullable=True)

    device_uuid = Column(String, nullable=True)
    device_name = Column(String, nullable=True)
    device_type = Column(String, nullable=True)
    platform = Column(String, nullable=True)

    last_ip_address = Column(String, nullable=True)

    otp_verified = Column(Boolean, default=False, nullable=False)
    is_login = Column(Boolean, default=False, nullable=False)

    last_seen_at = Column(DateTime(timezone=True), default=TimezoneHelpers.utcnow)
    login_at = Column(DateTime(timezone=True), default=TimezoneHelpers.utcnow)
    logout_at = Column(DateTime(timezone=True), nullable=True)

    # Relationship with AccountTable
    user_account = relationship(
        "AccountTable",
        back_populates="sessions"
    )

    admin = relationship(
        "AdminTable",
        back_populates="sessions"
    )
