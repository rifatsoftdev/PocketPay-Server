
from fastapi import BackgroundTasks, Request, HTTPException, status
from sqlalchemy.orm import Session
from decimal import Decimal

from app.constants import String
from app.models import AccountTable, WalletTable, TransactionTable, KYCTable
from app.services.transaction.service_charge import ServiceChargeService
from app.enums import TransactionType, TransactionMethod, TransactionStatus, KYCStatus
from app.utils import TimezoneHelpers, Generators
from app.services.notification.noticication_services import NotificationData, NotificationServices


class TransactionService:
    def __init__(
        self,
        db: Session,
        background_tasks: BackgroundTasks,
        request: Request,
    ):
        self.db = db
        self.background_tasks = background_tasks
        self.request = request

    def process_internal_transaction(
        self,
        sender_account: AccountTable,
        sender_password: str,
        receiver_account: AccountTable,
        amount: Decimal,
        tnx_type: TransactionType
    ):
        """Process transactions between PocketPay accounts."""
        try:
            if amount <= 0:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Amount must be greater than zero"
                )

            if sender_account.account_id == receiver_account.account_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Sender and receiver cannot be same"
                )

            sender_kyc: KYCTable = sender_account.user_kyc

            if (not sender_kyc or sender_kyc.kyc_status != KYCStatus.VERIFIED):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="",
                )

            sender_wallet: WalletTable = sender_account.wallet
            receiver_wallet: WalletTable = receiver_account.wallet

            if not sender_wallet:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Sender's wallet not found"
                )

            if not receiver_wallet:
                raise HTTPException(
                    status_code=404,
                    detail="Receiver's wallet not found"
                )

            if sender_wallet.currency != receiver_wallet.currency:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Sender and receiver wallets must use the same currency",
                )

            service_charge = ServiceChargeService(self.db).calculate(
                amount=amount,
                tnx_type=tnx_type,
                method=TransactionMethod.INTERNAL,
            )
            total_debit: Decimal = amount + service_charge

            if sender_wallet.available_balance < total_debit:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=String.INSUFFICIENT_BALANCE
                )

            transaction_id: str = Generators.generate_transaction_id()

            transaction = TransactionTable(
                transaction_id=transaction_id,
                transaction_type=tnx_type,
                method=TransactionMethod.INTERNAL,
                sender_account_id=sender_account.account_id,
                receiver_account_id=receiver_account.account_id,
                currency=sender_wallet.currency or "BDT",
                amount=amount,
                service_charge=service_charge,
                reference=transaction_id,
                status=TransactionStatus.SUCCESS
            )

            self.db.add(transaction)
            self.db.flush()

            sender_wallet.available_balance -= total_debit
            sender_wallet.total_debits = (sender_wallet.total_debits or Decimal("0")) + total_debit
            sender_wallet.total_service_charge = (
                (sender_wallet.total_service_charge or Decimal("0")) + service_charge
            )
            sender_wallet.last_updated = TimezoneHelpers.utcnow()

            receiver_wallet.available_balance += amount
            receiver_wallet.total_credits = (receiver_wallet.total_credits or Decimal("0")) + amount
            receiver_wallet.last_updated = TimezoneHelpers.utcnow()

            notifier = NotificationServices(self.db, self.background_tasks)
            shared_context = {
                "amount": amount,
                "service_charge": service_charge,
                "total": total_debit,
                "reference": transaction.reference,
                "transaction_id": transaction.transaction_id,
            }
            notifier.send_notification(NotificationData(
                user_id=sender_account.account_id,
                template="transaction.send_money",
                context={
                    **shared_context,
                    "receiver": getattr(receiver_account.user_profile, "full_name", receiver_account.account_number),
                },
                noty_type="transaction",
                metadata={"transaction_id": transaction.transaction_id},
            ))
            notifier.send_notification(NotificationData(
                user_id=receiver_account.account_id,
                template="transaction.receive_money",
                context={
                    **shared_context,
                    "sender": getattr(sender_account.user_profile, "full_name", sender_account.account_number),
                },
                noty_type="transaction",
                metadata={"transaction_id": transaction.transaction_id},
            ))

            self.db.commit()
            self.db.refresh(transaction)
            
            return transaction

        except HTTPException:
            self.db.rollback()
            raise

        except Exception:
            self.db.rollback()
            raise

    def process_external_transaction(
        self,
        sender_account: AccountTable,
        amount: Decimal,
        tnx_type: TransactionType,
        receiver_account: str,
        reference: str | None = None,
        account_id: str | None = None,
        account_name: str | None = None,
        meta_data: dict | None = None,
    ):
        """Debit a PocketPay wallet for a transaction to an external provider."""
        try:
            if amount <= 0:
                raise HTTPException(status_code=400, detail="Amount must be greater than zero")

            if tnx_type not in (
                TransactionType.BILL_PAYMENT,
                TransactionType.EDUCATION_FEE,
                TransactionType.MOBILE_RECHARGE,
                TransactionType.DONATION,
            ):
                raise HTTPException(status_code=400, detail="Unsupported external transaction type")

            wallet = (
                self.db.query(WalletTable)
                .filter(WalletTable.account_id == sender_account.account_id)
                .with_for_update()
                .first()
            )
            if not wallet:
                raise HTTPException(status_code=404, detail="Sender's wallet not found")

            service_charge = ServiceChargeService(self.db).calculate(
                amount=amount,
                tnx_type=tnx_type,
                method=TransactionMethod.EXTERNAL,
            )
            total_debit = amount + service_charge
            if wallet.available_balance < total_debit:
                raise HTTPException(status_code=400, detail=String.INSUFFICIENT_BALANCE)

            transaction_id = Generators.generate_transaction_id()
            transaction = TransactionTable(
                transaction_id=transaction_id,
                transaction_type=tnx_type,
                method=TransactionMethod.EXTERNAL,
                sender_account_id=sender_account.account_id,
                currency=wallet.currency or "BDT",
                amount=amount,
                service_charge=service_charge,
                reference=reference or transaction_id,
                meta_data={
                    **(meta_data or {}),
                    "external_account": receiver_account,
                    "provider_id": account_id,
                    "provider_name": account_name,
                },
                status=TransactionStatus.SUCCESS,
            )
            self.db.add(transaction)
            wallet.available_balance -= total_debit
            wallet.total_debits = (wallet.total_debits or Decimal("0")) + total_debit
            wallet.total_service_charge = (wallet.total_service_charge or Decimal("0")) + service_charge
            wallet.last_updated = TimezoneHelpers.utcnow()

            template = {
                TransactionType.BILL_PAYMENT: "transaction.billpay",
                TransactionType.EDUCATION_FEE: "transaction.billpay",
                TransactionType.MOBILE_RECHARGE: "transaction.recharge",
                TransactionType.DONATION: "transaction.donation",
            }[tnx_type]
            NotificationServices(self.db, self.background_tasks).send_notification(
                NotificationData(
                    user_id=sender_account.account_id,
                    template=template,
                    context={
                        "amount": amount,
                        "provider": account_name,
                        "organization": account_name,
                        "number": receiver_account,
                        "bill_account": receiver_account,
                        "service_charge": service_charge,
                        "total": total_debit,
                        "reference": transaction.reference,
                        "transaction_id": transaction.transaction_id,
                    },
                    noty_type="transaction",
                    metadata={"transaction_id": transaction.transaction_id},
                )
            )

            self.db.commit()
            self.db.refresh(transaction)
            return transaction
        
        except HTTPException:
            self.db.rollback()
            raise
        except Exception:
            self.db.rollback()
            raise
