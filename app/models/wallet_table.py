# PocketPay-Server/app/models/wallet_table.py

from sqlalchemy import (
    Column, String, DateTime, ForeignKey,
    Enum, Numeric, Integer
)
from sqlalchemy.orm import relationship

from app.core.db.database import Base
from app.enums import WalletMode, CardType, CardStatus
from app.utils import TimezoneHelpers, Generators



class WalletTable(Base):
    __tablename__ = "user_wallet"

    account_id = Column(
        String,
        ForeignKey("user_account.account_id"),
        primary_key=True,
        nullable=False
    )

    wallet_mode = Column(
        Enum(WalletMode),
        default=WalletMode.NORMAL,
        nullable=False
    )

    currency = Column(
        String(3),
        default="BDT",
        nullable=False
    )

    available_balance = Column(
        Numeric(18, 2),
        default=0,
        nullable=False
    )

    total_debits = Column(
        Numeric(18, 2),
        default=0,
        nullable=False
    )

    total_credits = Column(
        Numeric(18, 2),
        default=0,
        nullable=False
    )

    total_service_charge = Column(
        Numeric(18, 2),
        default=0,
        nullable=False
    )

    last_updated = Column(
        DateTime(timezone=True),
        default=TimezoneHelpers.utcnow,
        onupdate=TimezoneHelpers.utcnow
    )

    # Sender transactions
    sent_transactions = relationship(
        "TransactionTable",
        foreign_keys="TransactionTable.sender_account_id",
        back_populates="sender_wallet"
    )

    # Receiver transactions
    received_transactions = relationship(
        "TransactionTable",
        foreign_keys="TransactionTable.receiver_account_id",
        back_populates="receiver_wallet"
    )

    # Account relationship
    user_account = relationship(
        "AccountTable",
        back_populates="wallet"
    )


class CardTable(Base):
    __tablename__ = "user_cards"

    card_id = Column(
        String,
        primary_key=True,
        default=Generators.generate_card_id
    )

    account_id = Column(
        String,
        ForeignKey("user_account.account_id"),
        nullable=False,
        index=True
    )

    card_type = Column(
        Enum(CardType),
        nullable=False
    )

    card_status = Column(
        Enum(CardStatus),
        default=CardStatus.ACTIVE,
        nullable=False
    )

    card_number_token = Column(
        String,
        nullable=False,
        unique=True
    )

    card_holder_name = Column(
        String(100),
        nullable=False
    )

    expiry_month = Column(Integer, nullable=False)
    expiry_year = Column(Integer, nullable=False)

    currency = Column(
        String(3),
        default="BDT",
        nullable=False
    )

    # Only for prepaid cards
    prepaid_balance = Column(
        Numeric(18, 2),
        default=0,
        nullable=False
    )

    yearly_fee = Column(
        Numeric(18, 2),
        default=0,
        nullable=False
    )

    transaction_fee = Column(
        Numeric(18, 2),
        default=0,
        nullable=False
    )

    purchased_at = Column(
        DateTime(timezone=True),
        nullable=True
    )

    expires_at = Column(
        DateTime(timezone=True),
        nullable=True
    )

    created_at = Column(
        DateTime(timezone=True),
        default=TimezoneHelpers.utcnow,
        nullable=False
    )

    user_account = relationship(
        "AccountTable",
        back_populates="cards"
    )

