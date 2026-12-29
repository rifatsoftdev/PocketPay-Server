# PocketPay-Server/app/models/dev_table.py

from sqlalchemy import Column, String, DateTime, Boolean, ForeignKey, JSON, Text
from sqlalchemy.orm import relationship
from datetime import timedelta

from app.core.db.database import Base
from app.utils import TimezoneHelpers



class DevTable(Base):
    __tablename__ = "developer_list"

    dev_id = Column(String, primary_key=True)
    
    # Account Reference
    account_id = Column(
        String,
        ForeignKey("user_account.account_id"),
        nullable=False,
        index=True
    )

    # App / integration request details
    app_name = Column(String(100), nullable=True, index=True)
    description = Column(Text, nullable=True)
    website_url = Column(String(500), nullable=True)
    callback_url = Column(String(500), nullable=True)
    scopes = Column(JSON, nullable=True)
    environment = Column(String(20), nullable=False, default="test")

    # Request review state. `status` below remains the credential active flag
    # used by existing payment authentication queries.
    request_status = Column(String(20), nullable=False, default="pending", index=True)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    reviewed_by = Column(String, nullable=True)
    rejection_reason = Column(Text, nullable=True)

    # Credentials are assigned after a request is approved.
    api_key = Column(String, unique=True, index=True, nullable=True)
    secret_key = Column(String, nullable=True)

    status = Column(Boolean, default=False, nullable=False)

    # Timestamps
    created_at = Column(DateTime(timezone=True), default=TimezoneHelpers.utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), onupdate=TimezoneHelpers.utcnow, nullable=True)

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
