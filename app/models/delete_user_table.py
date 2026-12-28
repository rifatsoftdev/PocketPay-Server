# PocketPay-Server/app/models/delete_user_table.py

from sqlalchemy import (
    Column, String, DateTime, Boolean,
    ForeignKey, Integer
)
from sqlalchemy.orm import relationship

from app.core.db.database import Base
from app.utils import TimezoneHelpers



class DeletedUserTable(Base):
    __tablename__ = "deleted_user"

    id = Column(Integer, primary_key=True, autoincrement=True)
    
    # Original account reference (preserve audit after deletion)
    account_id = Column(
        String,
        ForeignKey("user_account.account_id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )

    # Account information snapshot
    full_name = Column(String(100), nullable=False)
    email_address = Column(String(255), nullable=False)
    country_code = Column(String(4), nullable=True)
    phone_number = Column(String(20), nullable=True)

    # Deletion request information
    reason = Column(String, nullable=True)
    requested_at = Column(
        DateTime(timezone=True),
        default=TimezoneHelpers.utcnow,
        nullable=False
    )
    scheduled_delete_at = Column(
        DateTime(timezone=True),
        nullable=False
    )

    # Processing status
    is_processed = Column(Boolean, default=False, nullable=False)
    processed_at = Column(DateTime(timezone=True), nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        default=TimezoneHelpers.utcnow,
        nullable=False
    )
    updated_at = Column(
        DateTime(timezone=True),
        default=TimezoneHelpers.utcnow,
        onupdate=TimezoneHelpers.utcnow
    )

    account = relationship(
        "AccountTable",
        back_populates="deletion_requests"
    )
