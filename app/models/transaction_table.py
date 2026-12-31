# PocketPay-Server/app/models/transaction_table.py

from sqlalchemy import Column, String, DateTime, ForeignKey, Enum, Numeric, JSON
from sqlalchemy.orm import relationship

from app.core.db.database import Base
from app.enums import TransactionType, TransactionStatus, TransactionMethod, CardTransactionType, BankTransactionType
from app.utils import TimezoneHelpers, Generators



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


class CardTransactionTable(Base):
    __tablename__ = "card_transactions"

    transaction_id = Column(
        String,
        primary_key=True,
        default=Generators.generate_transaction_id
    )

    card_id = Column(
        String,
        ForeignKey("user_cards.card_id"),
        nullable=False,
        index=True
    )

    amount = Column(
        Numeric(18, 2),
        nullable=False
    )

    currency = Column(
        String(3),
        nullable=False
    )

    transaction_fee = Column(
        Numeric(18, 2),
        default=0,
        nullable=False
    )

    merchant_name = Column(String(150))

    transaction_type = Column(
        Enum(CardTransactionType),
        nullable=False
    )

    status = Column(
        Enum(TransactionStatus),
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        default=TimezoneHelpers.utcnow,
        nullable=False
    )


class BankTransactionTable(Base):
    __tablename__ = "bank_transactions"

    transaction_id = Column(
        String(50),
        primary_key=True,
        default=Generators.generate_transaction_id
    )

    # Bank Reference
    bank_id = Column(
        String(50),
        ForeignKey("bank_list.bank_id"),
        nullable=False,
        index=True
    )

    # Account Reference
    account_id = Column(
        String,
        ForeignKey("user_account.account_id"),
        nullable=False,
        index=True
    )

    # Transaction Information
    transaction_type = Column(
        Enum(BankTransactionType),
        nullable=False
    )

    amount = Column(
        Numeric(18, 2),
        nullable=False
    )

    currency = Column(
        String(3),
        nullable=False
    )

    service_charge = Column(
        Numeric(18, 2),
        default=0,
        nullable=False
    )

    # External Bank Reference
    bank_reference = Column(
        String(150),
        nullable=True,
        index=True
    )

    # Recipient / Sender Information
    sender_account_number = Column(
        String(100),
        nullable=True
    )

    receiver_account_number = Column(
        String(100),
        nullable=True
    )

    receiver_name = Column(
        String(150),
        nullable=True
    )

    # Transaction Status
    status = Column(
        Enum(TransactionStatus),
        default=TransactionStatus.PENDING,
        nullable=False
    )

    description = Column(
        String(500),
        nullable=True
    )

    failure_reason = Column(
        String(500),
        nullable=True
    )

    # Timestamps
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

    # Relationships
    bank = relationship(
        "BankTable",
        back_populates="transactions"
    )

    user_account = relationship(
        "AccountTable"
    )


