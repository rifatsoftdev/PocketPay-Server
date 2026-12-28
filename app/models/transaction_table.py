# PocketPay-Server/app/models/transaction_table.py

from sqlalchemy import Column, String, DateTime, ForeignKey, Enum, Numeric, JSON
from sqlalchemy.orm import relationship

from app.core.db.database import Base
from app.enums import TransactionType, TransactionStatus, TransactionMethod
from app.utils import TimezoneHelpers



class TransactionTable(Base):
    __tablename__ = "transactions"

    transaction_id = Column(
        String,
        primary_key=True,
        index=True
    )

    # Sender wallet
    sender_account_id = Column(
        String,
        ForeignKey("user_wallet.account_id"),
        nullable=True,
        index=True
    )

    # Receiver wallet
    receiver_account_id = Column(
        String,
        ForeignKey("user_wallet.account_id"),
        nullable=True,
        index=True
    )

    transaction_type = Column(
        Enum(TransactionType),
        nullable=False
    )

    method = Column(
        Enum(TransactionMethod),
        nullable=False
    )

    currency = Column(
        String(3),
        default="BDT",
        nullable=False
    )

    amount = Column(
        Numeric(18, 2),
        nullable=False
    )

    service_charge = Column(
        Numeric(18, 2),
        default=0,
        nullable=False
    )

    reference = Column(
        String,
        nullable=True
    )

    meta_data = Column(
        JSON,
        nullable=True
    )

    status = Column(
        Enum(TransactionStatus),
        default=TransactionStatus.PENDING,
        nullable=False
    )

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

    # Sender relationship
    sender_wallet = relationship(
        "WalletTable",
        foreign_keys=[sender_account_id],
        back_populates="sent_transactions"
    )

    # Receiver relationship
    receiver_wallet = relationship(
        "WalletTable",
        foreign_keys=[receiver_account_id],
        back_populates="received_transactions"
    )
