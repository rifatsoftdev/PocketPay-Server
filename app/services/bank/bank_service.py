from fastapi import HTTPException, Request, BackgroundTasks, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from typing import List
from decimal import Decimal

from admin.enums import AdminRole
from app.core.logger import app_logger

from app.constants import String
from app.models import BankTable, WalletTable, TransactionTable, AccountTable
from app.enums import (
    ActivityStatus,
    NotificationType,
    TransactionMethod,
    TransactionStatus,
    TransactionType,
)
from app.schema import (
    BankCreateRequest,
    BankListOutResponse,
    BankStatusRequest,
    BankTransactionReviewRequest,
    BankUpdateRequest,
    BankToPocketRequest,
    GlobalResponse,
    PocketToBankRequest,
)
from app.utils import Generators, TimezoneHelpers
from app.services.notification.notification_services import NotificationServices, NotificationData
from app.services.admin.admin_verification import AdminVerificationService
from app.services.auth.user_verification import UserVerificationService
from app.services.transaction.service_charge import ServiceChargeService



class BankServises:
    def __init__(
        self,
        db: Session,
        background_tasks: BackgroundTasks,
        request: Request,
    ):
        self.db = db
        self.background_tasks = background_tasks
        self.request = request

    def _verify_user(self, password: str, supplied_user_id: str | None = None) -> AccountTable:
        user, _ = UserVerificationService(db=self.db, request=self.request).verify_authorization(
            advance_check=True,
            user_password=password,
        )
        if supplied_user_id and supplied_user_id != user.account_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=String.INVALID_TOKEN)
        return user

    def get_banks(self) -> GlobalResponse:
        try:
            banks: List[BankTable] = self.db.query(BankTable).filter(
                BankTable.status == ActivityStatus.ACTIVE,
                BankTable.is_active.is_(True),
            ).order_by(BankTable.sort_order, BankTable.bank_name).all()

            bank_out = [BankListOutResponse.model_validate(bank) for bank in banks]
            app_logger.debug("Active bank list retrieved: count=%s", len(bank_out))

            return GlobalResponse(
                success=True,
                message="Bank list fetched successfully",
                data={
                    "banks": bank_out
                }
            )

        except HTTPException:
            raise

        except Exception as e:
            app_logger.exception("Bank list retrieval failed")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=String.SERVER_ERROR
            )

    def pocket_to_bank(self, payload: PocketToBankRequest) -> GlobalResponse:
        try:
            user = self._verify_user(payload.password, payload.user_id)
            amount = Decimal(payload.amount)
            reference = payload.reference or "N/A"

            bank = self.db.query(BankTable).filter(
                BankTable.bank_id == payload.bank_id,
                BankTable.status == ActivityStatus.ACTIVE,
                BankTable.is_active.is_(True),
            ).first()
            if not bank:
                raise HTTPException(status_code=404, detail="Bank not found")
            if not bank.supports_withdraw:
                raise HTTPException(status_code=400, detail="This bank does not support withdrawals")

            wallet = self.db.query(WalletTable).filter(
                WalletTable.account_id == user.account_id
            ).with_for_update().first()
            if not wallet:
                raise HTTPException(status_code=404, detail=String.WALLET_NOT_FOUND)
            if wallet.currency != bank.currency_code:
                raise HTTPException(status_code=400, detail="Bank and wallet currencies do not match")

            service_charge = ServiceChargeService(self.db).calculate(
                amount=amount,
                tnx_type=TransactionType.WITHDRAW,
                method=TransactionMethod.BANK,
            )
            total_debit = amount + service_charge
            if wallet.available_balance < total_debit:
                raise HTTPException(status_code=400, detail=String.INSUFFICIENT_BALANCE)

            transaction = TransactionTable(
                transaction_id=Generators.generate_transaction_id(),
                transaction_type=TransactionType.WITHDRAW,
                method=TransactionMethod.BANK,
                sender_account_id=user.account_id,
                currency=wallet.currency,
                amount=amount,
                service_charge=service_charge,
                reference=reference,
                status=TransactionStatus.PENDING,
                meta_data={
                    "bank_id": bank.bank_id,
                    "bank_name": bank.bank_name,
                    "bank_account": payload.bank_account,
                    "bank_account_name": payload.bank_account_name,
                    "bank_logo": bank.bank_logo
                }
            )
            self.db.add(transaction)
            self.db.flush()

            wallet.available_balance -= total_debit
            wallet.total_debits = (wallet.total_debits or Decimal("0")) + total_debit
            wallet.total_service_charge = (wallet.total_service_charge or Decimal("0")) + service_charge
            wallet.last_updated = TimezoneHelpers.utcnow()

            NotificationServices(db=self.db, background_tasks=self.background_tasks).send_notification(
                NotificationData(
                    account_id=user.account_id,
                    email_address=user.email_address,
                    title="Bank withdrawal requested",
                    body=f"Your withdrawal request of {amount} {wallet.currency} is awaiting verification.",
                    notification_type=NotificationType.TRANSACTION,
                    send_push=True,
                )
            )

            self.db.commit()
            self.db.refresh(wallet)
            self.db.refresh(transaction)
            app_logger.info("Bank withdrawal requested: transaction_id=%s account_id=%s", transaction.transaction_id, user.account_id)

            return GlobalResponse(
                success=True,
                message="Bank withdrawal request submitted and is awaiting verification",
                data={
                    "transaction_id": transaction.transaction_id,
                    "amount": str(amount),
                    "service_charge": str(service_charge),
                    "total_debited": str(total_debit),
                    "status": transaction.status.value,
                }
            )

        except HTTPException:
            raise

        except Exception as e:
            self.db.rollback()
            app_logger.exception("Pocket-to-bank transfer failed")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=String.SERVER_ERROR
            )

    def bank_to_pocket(self, payload: BankToPocketRequest):
        try:
            user = self._verify_user(payload.password, payload.user_id)
            amount = Decimal(payload.amount)
            reference = payload.reference.strip()
            if not reference:
                raise HTTPException(status_code=422, detail="Bank reference cannot be blank")

            bank = self.db.query(BankTable).filter(
                BankTable.bank_id == payload.bank_id,
                BankTable.status == ActivityStatus.ACTIVE,
                BankTable.is_active.is_(True),
            ).first()
            if not bank:
                raise HTTPException(status_code=404, detail="Bank not found")
            if not bank.supports_deposit:
                raise HTTPException(status_code=400, detail="This bank does not support deposits")
            wallet = self.db.query(WalletTable).filter(
                WalletTable.account_id == user.account_id
            ).first()
            if not wallet:
                raise HTTPException(status_code=404, detail=String.WALLET_NOT_FOUND)
            if wallet.currency != bank.currency_code:
                raise HTTPException(status_code=400, detail="Bank and wallet currencies do not match")

            matching_references = self.db.query(TransactionTable).filter(
                TransactionTable.transaction_type == TransactionType.DEPOSIT,
                TransactionTable.method == TransactionMethod.BANK,
                TransactionTable.reference == reference,
                TransactionTable.status.in_((TransactionStatus.PENDING, TransactionStatus.SUCCESS)),
            ).all()
            if any(
                (item.meta_data or {}).get("bank_id") == bank.bank_id
                for item in matching_references
            ):
                raise HTTPException(status_code=409, detail="This bank transfer reference has already been submitted")

            transaction = TransactionTable(
                transaction_id=Generators.generate_transaction_id(),
                transaction_type=TransactionType.DEPOSIT,
                method=TransactionMethod.BANK,
                receiver_account_id=user.account_id,
                currency=bank.currency_code,
                amount=amount,
                service_charge=Decimal("0.00"),
                reference=reference,
                status=TransactionStatus.PENDING,
                meta_data={
                    "bank_id": bank.bank_id,
                    "bank_name": bank.bank_name,
                    "bank_account": payload.bank_account,
                    "bank_account_name": payload.bank_account_name,
                    "bank_logo": bank.bank_logo
                }
            )
            self.db.add(transaction)
            self.db.flush()
            NotificationServices(db=self.db, background_tasks=self.background_tasks).send_notification(
                NotificationData(
                    account_id=user.account_id,
                    email_address=user.email_address,
                    notification_template="transaction.deposit",
                    template_context={
                        "amount": amount,
                        "sender": bank.bank_name,
                        "reference": reference,
                        "transaction_id": transaction.transaction_id,
                    },
                    notification_type=NotificationType.TRANSACTION,
                    send_push=True,
                    send_email=True,
                )
            )

            self.db.commit()
            self.db.refresh(transaction)
            app_logger.info("Bank deposit requested: transaction_id=%s account_id=%s", transaction.transaction_id, user.account_id)

            return GlobalResponse(
                success=True,
                message="Bank deposit request submitted and is awaiting verification",
                data={
                    "transaction_id": transaction.transaction_id,
                    "amount": str(amount),
                    "status": transaction.status.value,
                }
            )

        except HTTPException:
            raise

        except Exception as e:
            self.db.rollback()
            app_logger.exception("Bank-to-pocket transfer failed")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=String.SERVER_ERROR
            )


class BankServisesAdmin:
    def __init__(
        self,
        db: Session,
        background_tasks: BackgroundTasks,
        request: Request,
    ):
        self.db = db
        self.background_tasks = background_tasks
        self.request = request

    @staticmethod
    def _serialize(bank: BankTable) -> dict:
        return {
            "bank_id": bank.bank_id,
            "bank_name": bank.bank_name,
            "short_name": bank.short_name,
            "bank_logo": bank.bank_logo,
            "description": bank.description,
            "swift_code": bank.swift_code,
            "routing_number": bank.routing_number,
            "country_code": bank.country_code,
            "country_name": bank.country_name,
            "currency_code": bank.currency_code,
            "bank_type": bank.bank_type,
            "is_gateway": bank.is_gateway,
            "supports_transfer": bank.supports_transfer,
            "supports_deposit": bank.supports_deposit,
            "supports_withdraw": bank.supports_withdraw,
            "bank_api": bank.bank_api,
            "meta_data": bank.meta_data,
            "sort_order": bank.sort_order,
            "status": bank.status.value,
            "is_active": bank.is_active,
            "created_at": bank.created_at,
            "updated_at": bank.updated_at,
        }

    def _verify_admin(self, moderator_required: bool = False):
        admin = AdminVerificationService(db=self.db, request=self.request).verify_authorization()
        if moderator_required and AdminRole(admin.role) == AdminRole.VIEWER:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Moderator or super admin role required",
            )
        return admin

    def _get_bank(self, bank_id: str) -> BankTable:
        bank = self.db.query(BankTable).filter(BankTable.bank_id == bank_id).first()
        if not bank:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Bank not found")
        return bank

    def get_all_banks(self) -> GlobalResponse:
        self._verify_admin()
        try:
            banks = self.db.query(BankTable).order_by(
                BankTable.sort_order,
                BankTable.bank_name,
            ).all()
            return GlobalResponse(
                success=True,
                message="Banks fetched successfully",
                data={"banks": [self._serialize(bank) for bank in banks]},
            )
        except Exception:
            app_logger.exception("Admin bank list retrieval failed")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=String.SERVER_ERROR,
            )

    def get_bank(self, bank_id: str) -> GlobalResponse:
        self._verify_admin()
        try:
            bank = self._get_bank(bank_id)
            return GlobalResponse(
                success=True,
                message="Bank fetched successfully",
                data={"bank": self._serialize(bank)},
            )
        except HTTPException:
            raise
        except Exception:
            app_logger.exception("Admin bank retrieval failed: bank_id=%s", bank_id)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=String.SERVER_ERROR,
            )

    def add_new_bank(self, payload: BankCreateRequest) -> GlobalResponse:
        self._verify_admin(moderator_required=True)
        values = payload.model_dump()
        for field, value in values.items():
            if isinstance(value, str):
                values[field] = value.strip()

        for required_field in ("bank_name", "country_code", "country_name", "currency_code"):
            if not values[required_field]:
                raise HTTPException(status_code=422, detail=f"{required_field} cannot be blank")
        if len(values["currency_code"]) != 3:
            raise HTTPException(status_code=422, detail="currency_code must contain exactly 3 characters")

        bank = BankTable(
            bank_id=Generators.generate_id("bank"),
            **values,
            status=ActivityStatus.ACTIVE,
            is_active=True,
        )
        try:
            self.db.add(bank)
            self.db.commit()
            self.db.refresh(bank)
            app_logger.info("Bank added by admin: bank_id=%s", bank.bank_id)
            return GlobalResponse(
                success=True,
                message="Bank added successfully",
                data={"bank": self._serialize(bank)},
            )
        except IntegrityError:
            self.db.rollback()
            app_logger.warning("Bank creation conflict: bank_id=%s", bank.bank_id)
            raise HTTPException(status_code=409, detail="Bank could not be added because of a duplicate value")
        except Exception:
            self.db.rollback()
            app_logger.exception("Admin bank creation failed")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=String.SERVER_ERROR,
            )

    def update_bank(self, bank_id: str, payload: BankUpdateRequest) -> GlobalResponse:
        self._verify_admin(moderator_required=True)
        bank = self._get_bank(bank_id)
        updates = payload.model_dump(exclude_unset=True)
        if not updates:
            raise HTTPException(status_code=400, detail="At least one bank field must be provided")

        required_fields = {"bank_name", "country_code", "country_name", "currency_code"}
        for field, value in updates.items():
            if isinstance(value, str):
                value = value.strip()
                updates[field] = value
            if field in required_fields and value is None:
                raise HTTPException(status_code=422, detail=f"{field} cannot be null")
            if field in required_fields and not value:
                raise HTTPException(status_code=422, detail=f"{field} cannot be blank")
            if field == "currency_code" and value is not None and len(value) != 3:
                raise HTTPException(status_code=422, detail="currency_code must contain exactly 3 characters")

        try:
            for field, value in updates.items():
                setattr(bank, field, value)
            self.db.commit()
            self.db.refresh(bank)
            app_logger.info("Bank updated by admin: bank_id=%s", bank_id)
            return GlobalResponse(
                success=True,
                message="Bank updated successfully",
                data={"bank": self._serialize(bank)},
            )
        except IntegrityError:
            self.db.rollback()
            app_logger.warning("Bank update conflict: bank_id=%s", bank_id)
            raise HTTPException(status_code=409, detail="Bank could not be updated because of a duplicate value")
        except Exception:
            self.db.rollback()
            app_logger.exception("Admin bank update failed: bank_id=%s", bank_id)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=String.SERVER_ERROR,
            )

    def set_bank_status(self, bank_id: str, payload: BankStatusRequest) -> GlobalResponse:
        self._verify_admin(moderator_required=True)
        bank = self._get_bank(bank_id)
        bank.status = ActivityStatus.ACTIVE if payload.is_active else ActivityStatus.INACTIVE
        bank.is_active = payload.is_active
        try:
            self.db.commit()
            self.db.refresh(bank)
            app_logger.info("Bank status updated by admin: bank_id=%s active=%s", bank_id, payload.is_active)
            return GlobalResponse(
                success=True,
                message="Bank activated successfully" if payload.is_active else "Bank deactivated successfully",
                data={"bank": self._serialize(bank)},
            )
        except Exception:
            self.db.rollback()
            app_logger.exception("Admin bank status update failed: bank_id=%s", bank_id)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=String.SERVER_ERROR,
            )

    def active_bank(self, bank_id: str) -> GlobalResponse:
        return self.set_bank_status(bank_id, BankStatusRequest(is_active=True))

    def inactive_bank(self, bank_id: str) -> GlobalResponse:
        return self.set_bank_status(bank_id, BankStatusRequest(is_active=False))

    def get_pending_bank_transactions(self) -> GlobalResponse:
        self._verify_admin()
        transactions = self.db.query(TransactionTable).filter(
            TransactionTable.method == TransactionMethod.BANK,
            TransactionTable.status == TransactionStatus.PENDING,
            TransactionTable.transaction_type.in_((TransactionType.DEPOSIT, TransactionType.WITHDRAW)),
        ).order_by(TransactionTable.created_at).all()

        return GlobalResponse(
            success=True,
            message="Pending bank transactions fetched successfully",
            data={
                "transactions": [
                    {
                        "transaction_id": transaction.transaction_id,
                        "transaction_type": transaction.transaction_type.value,
                        "account_id": transaction.receiver_account_id or transaction.sender_account_id,
                        "amount": str(transaction.amount),
                        "service_charge": str(transaction.service_charge or Decimal("0")),
                        "currency": transaction.currency,
                        "reference": transaction.reference,
                        "meta_data": transaction.meta_data or {},
                        "created_at": transaction.created_at,
                    }
                    for transaction in transactions
                ]
            },
        )

    def review_bank_transaction(
        self,
        transaction_id: str,
        payload: BankTransactionReviewRequest,
    ) -> GlobalResponse:
        self._verify_admin(moderator_required=True)
        try:
            transaction = self.db.query(TransactionTable).filter(
                TransactionTable.transaction_id == transaction_id,
                TransactionTable.method == TransactionMethod.BANK,
                TransactionTable.transaction_type.in_((TransactionType.DEPOSIT, TransactionType.WITHDRAW)),
            ).with_for_update().first()
            if not transaction:
                raise HTTPException(status_code=404, detail="Pending bank transaction not found")
            if transaction.status != TransactionStatus.PENDING:
                raise HTTPException(status_code=409, detail="Bank transaction has already been reviewed")

            if transaction.transaction_type == TransactionType.DEPOSIT and payload.is_approved:
                wallet = self.db.query(WalletTable).filter(
                    WalletTable.account_id == transaction.receiver_account_id
                ).with_for_update().first()
                if not wallet:
                    raise HTTPException(status_code=404, detail="Deposit wallet not found")

                wallet.available_balance += transaction.amount
                wallet.total_credits = (wallet.total_credits or Decimal("0")) + transaction.amount
                wallet.last_updated = Helpers.utc6dhaka()
            elif transaction.transaction_type == TransactionType.WITHDRAW and not payload.is_approved:
                wallet = self.db.query(WalletTable).filter(
                    WalletTable.account_id == transaction.sender_account_id
                ).with_for_update().first()
                if not wallet:
                    raise HTTPException(status_code=404, detail="Withdrawal wallet not found")

                refund = transaction.amount + (transaction.service_charge or Decimal("0"))
                wallet.available_balance += refund
                wallet.total_debits = (wallet.total_debits or Decimal("0")) - refund
                wallet.total_service_charge = (
                    wallet.total_service_charge or Decimal("0")
                ) - (transaction.service_charge or Decimal("0"))
                wallet.last_updated = Helpers.utc6dhaka()

            transaction.status = (
                TransactionStatus.SUCCESS if payload.is_approved else TransactionStatus.FAILED
            )

            self.db.commit()
            self.db.refresh(transaction)
            return GlobalResponse(
                success=True,
                message="Bank transaction approved" if payload.is_approved else "Bank transaction rejected",
                data={
                    "transaction_id": transaction.transaction_id,
                    "transaction_type": transaction.transaction_type.value,
                    "status": transaction.status.value,
                    "amount": str(transaction.amount),
                },
            )
        except HTTPException:
            self.db.rollback()
            raise
        except Exception:
            self.db.rollback()
            app_logger.exception("Bank transaction review failed: transaction_id=%s", transaction_id)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=String.SERVER_ERROR,
            )

