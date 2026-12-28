# PocketPay-Server/app/models/transaction_fee_table.py

from sqlalchemy import Column, String, DateTime, Enum, Numeric, Boolean

from app.core.db.database import Base
from app.enums import TransactionType, TransactionMethod, FeeType, FeePayer, FeeCalculationType
from app.utils import TimezoneHelpers



class TransactionFeeTable(Base):
    __tablename__ = "transaction_fee"

    fee_id = Column(String, primary_key=True, index=True)

    transaction_type = Column(
        Enum(TransactionType),
        nullable=False,
    )

    transaction_method = Column(
        Enum(TransactionMethod),
        nullable=True,
    )

    fee_type = Column(
        Enum(FeeType),
        nullable=False,
    )

    calculation_type = Column(
        Enum(FeeCalculationType),
        nullable=False,
    )

    fee_value = Column(Numeric(12, 4), nullable=False)

    minimum_fee = Column(
        Numeric(12, 2),
        nullable=True,
    )

    maximum_fee = Column(
        Numeric(12, 2),
        nullable=True,
    )

    fee_payer = Column(
        Enum(FeePayer),
        nullable=False,
    )

    is_active = Column(Boolean, default=True, nullable=False)

    effective_from = Column(DateTime(timezone=True))
    created_at = Column(
        DateTime(timezone=True),
        default=TimezoneHelpers.utcnow,
        nullable=False,
    )
