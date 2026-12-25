from decimal import Decimal, InvalidOperation

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.logger import app_logger
from app.enums import FeeCalculationType, FeePayer
from app.models import TransactionFeeTable
from app.schema import GlobalResponse


class TransactionFeeServices:
    EDITABLE_FIELDS = {
        "calculation_type",
        "fee_value",
        "minimum_fee",
        "maximum_fee",
        "fee_payer",
        "is_active",
    }

    def __init__(self, db: Session):
        self.db = db

    @staticmethod
    def _serialize(fee: TransactionFeeTable) -> dict:
        return {
            "fee_id": fee.fee_id,
            "transaction_type": fee.transaction_type.value,
            "transaction_method": fee.transaction_method.value if fee.transaction_method else None,
            "fee_type": fee.fee_type.value,
            "calculation_type": fee.calculation_type.value,
            "fee_value": str(fee.fee_value),
            "minimum_fee": str(fee.minimum_fee) if fee.minimum_fee is not None else None,
            "maximum_fee": str(fee.maximum_fee) if fee.maximum_fee is not None else None,
            "fee_payer": fee.fee_payer.value,
            "is_active": fee.is_active,
            "effective_from": fee.effective_from.isoformat() if fee.effective_from else None,
            "created_at": fee.created_at.isoformat() if fee.created_at else None,
        }

    def get_fees(self) -> GlobalResponse:
        try:
            fees = (
                self.db.query(TransactionFeeTable)
                .order_by(
                    TransactionFeeTable.transaction_type,
                    TransactionFeeTable.transaction_method,
                    TransactionFeeTable.fee_type,
                )
                .all()
            )
            app_logger.debug("Transaction fees retrieved: count=%s", len(fees))
            return GlobalResponse(
                success=True,
                message="Transaction fees fetched successfully",
                data={"fees": [self._serialize(fee) for fee in fees]},
            )
        except Exception:
            app_logger.exception("Transaction fee retrieval failed")
            raise

    def update_fee(self, fee_id: str, payload: dict) -> GlobalResponse:
        unknown_fields = set(payload) - self.EDITABLE_FIELDS
        if unknown_fields:
            raise HTTPException(
                status_code=422,
                detail=f"Fields cannot be updated: {', '.join(sorted(unknown_fields))}",
            )
        if not payload:
            raise HTTPException(status_code=400, detail="At least one fee field is required")

        fee = self.db.query(TransactionFeeTable).filter(
            TransactionFeeTable.fee_id == fee_id
        ).first()
        if not fee:
            raise HTTPException(status_code=404, detail="Transaction fee not found")

        try:
            if "calculation_type" in payload:
                fee.calculation_type = FeeCalculationType(payload["calculation_type"])
            if "fee_payer" in payload:
                fee.fee_payer = FeePayer(payload["fee_payer"])
            if "fee_value" in payload:
                fee.fee_value = self._decimal_value(payload["fee_value"], "fee_value", nullable=False)
            if "minimum_fee" in payload:
                fee.minimum_fee = self._decimal_value(payload["minimum_fee"], "minimum_fee")
            if "maximum_fee" in payload:
                fee.maximum_fee = self._decimal_value(payload["maximum_fee"], "maximum_fee")
            if "is_active" in payload:
                if not isinstance(payload["is_active"], bool):
                    raise ValueError("is_active must be a boolean")
                fee.is_active = payload["is_active"]

            if fee.minimum_fee is not None and fee.maximum_fee is not None:
                if fee.minimum_fee > fee.maximum_fee:
                    raise ValueError("minimum_fee cannot be greater than maximum_fee")

            self.db.commit()
            self.db.refresh(fee)
            app_logger.info("Transaction fee updated: fee_id=%s", fee_id)
            return GlobalResponse(
                success=True,
                message="Transaction fee updated successfully",
                data={"fee": self._serialize(fee)},
            )
        except HTTPException:
            self.db.rollback()
            raise
        except (ValueError, InvalidOperation) as exc:
            self.db.rollback()
            raise HTTPException(status_code=400, detail=str(exc))
        except Exception:
            self.db.rollback()
            app_logger.exception("Transaction fee update failed: fee_id=%s", fee_id)
            raise

    @staticmethod
    def _decimal_value(value, field: str, nullable: bool = True) -> Decimal | None:
        if value is None and nullable:
            return None
        try:
            number = Decimal(str(value))
        except (InvalidOperation, TypeError, ValueError):
            raise ValueError(f"{field} must be a valid number")
        if not number.is_finite():
            raise ValueError(f"{field} must be a finite number")
        if number < 0:
            raise ValueError(f"{field} cannot be negative")
        return number
