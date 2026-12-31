from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy.orm import Session

from app.enums import FeeCalculationType, TransactionMethod, TransactionType
from app.models import TransactionFeeTable


class ServiceChargeService:
    def __init__(self, db: Session):
        self.db = db

    def calculate(
        self,
        amount: Decimal,
        tnx_type: TransactionType,
        method: TransactionMethod = TransactionMethod.INTERNAL,
    ) -> Decimal:
        if amount < 0:
            raise ValueError("Amount cannot be negative")

        fee = (
            self.db.query(TransactionFeeTable)
            .filter(
                TransactionFeeTable.transaction_type == tnx_type,
                TransactionFeeTable.transaction_method == method,
                TransactionFeeTable.is_active.is_(True),
            )
            .order_by(TransactionFeeTable.effective_from.desc())
            .first()
        )
        if fee is None:
            # A null method is a transaction-type-wide default.
            fee = (
                self.db.query(TransactionFeeTable)
                .filter(
                    TransactionFeeTable.transaction_type == tnx_type,
                    TransactionFeeTable.transaction_method.is_(None),
                    TransactionFeeTable.is_active.is_(True),
                )
                .order_by(TransactionFeeTable.effective_from.desc())
                .first()
            )

        if fee is None:
            # If this transaction type only has a method-specific fee, use it.
            fee = (
                self.db.query(TransactionFeeTable)
                .filter(
                    TransactionFeeTable.transaction_type == tnx_type,
                    TransactionFeeTable.is_active.is_(True),
                )
                .order_by(TransactionFeeTable.effective_from.desc())
                .first()
            )

        if fee is None:
            return Decimal("0.00")

        value = Decimal(fee.fee_value or 0)
        
        if fee.calculation_type == FeeCalculationType.FIXED:
            charge = value

        elif fee.calculation_type == FeeCalculationType.PERCENTAGE:
            charge = amount * value / Decimal("100")

        elif fee.calculation_type == FeeCalculationType.FIXED_AND_PERCENTAGE:
            charge = value + amount * value / Decimal("100")

        else:
            charge = Decimal("0")

        if fee.minimum_fee is not None:
            charge = max(charge, Decimal(fee.minimum_fee))
        if fee.maximum_fee is not None:
            charge = min(charge, Decimal(fee.maximum_fee))

        return charge.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
