# PocketPay-Server/app/models/notification_table.py

from sqlalchemy import Column, String, DateTime, Boolean, ForeignKey, Enum, JSON, Index
from sqlalchemy.orm import relationship

from app.core.db.database import Base
from app.enums import NotificationType, NotificationCreator
from app.utils import TimezoneHelpers



class NotificationTable(Base):
    __tablename__ = "notifications"

    notification_id = Column(String, primary_key=True)

    # Receiver
    account_id = Column(
        String,
        ForeignKey("user_account.account_id"),
        nullable=False,
        index=True
    )

    # Notification Content
    type = Column(
        Enum(NotificationType),
        nullable=False
    )

    title = Column(String, nullable=False)
    body = Column(String, nullable=False)
    img_url = Column(String, nullable=True)

    # Additional Data
    meta_data = Column(JSON, nullable=True)

    # Creator
    creator = Column(
        Enum(NotificationCreator),
        default=NotificationCreator.SYSTEM,
        nullable=False
    )

    # Read Status
    is_read = Column(Boolean, default=False, nullable=False)
    read_at = Column(DateTime(timezone=True), nullable=True)

    # Timestamps
    created_at = Column(
        DateTime(timezone=True),
        default=TimezoneHelpers.utcnow,
        nullable=False
    )

    # Relationship
    user_account = relationship(
        "AccountTable",
        foreign_keys=[account_id],
        back_populates="notifications"
    )

    __table_args__ = (
        Index(
            "ix_notifications_account_created",
            "account_id",
            "created_at"
        ),
    )
