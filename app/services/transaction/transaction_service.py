
from fastapi import BackgroundTasks, Request, HTTPException, status
from sqlalchemy.orm import Session
from decimal import Decimal

from app.constants import String
from app.models import AccountTable, WalletTable, TransactionTable, KYCTable
from app.services.transaction.service_charge import ServiceChargeService
from app.enums import TransactionType, TransactionMethod, TransactionStatus, KYCStatus, NotificationType
from app.utils import TimezoneHelpers, Generators, Hashing
from app.services.notification.notification_services import NotificationServices, NotificationData, NotificationEvent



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
        reference: str,
        tnx_type: TransactionType
    ) -> TransactionTable:
        """Process transactions between PocketPay accounts."""
        try:

            if not Hashing.verify_password(sender_password, sender_account.password_hash):
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail=String.INVALID_PASSWORD
                )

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
                reference=reference,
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

            notifier = NotificationServices(
                self.db,
                self.background_tasks
            )
            shared_context = {
                "amount": str(amount),
                "currency": transaction.currency,
                "txn_id": transaction.transaction_id,
                "date": transaction.created_at.isoformat() if transaction.created_at else TimezoneHelpers.utcnow().isoformat(),
            }
            notifier.send_notification(NotificationData(
                account_id=sender_account.account_id,
                email_address=sender_account.email_address,
                fcm_token=next((session.fcm_token for session in sender_account.sessions if session.fcm_token), None),
                notification_event=NotificationEvent.MONEY_SENT,
                template_context={
                    **shared_context,
                    "name": getattr(sender_account.user_profile, "full_name", None) or "PocketPay user",
                    "recipient": getattr(receiver_account.user_profile, "full_name", None) or receiver_account.account_number,
                    "fee": str(service_charge),
                },
                notification_type=NotificationType.TRANSACTION,
                notification_metadata={"transaction_id": transaction.transaction_id},
                send_email=True,
                send_push=True,
            ))
            notifier.send_notification(NotificationData(
                account_id=receiver_account.account_id,
                email_address=receiver_account.email_address,
                fcm_token=next((session.fcm_token for session in receiver_account.sessions if session.fcm_token), None),
                notification_event=NotificationEvent.MONEY_RECEIVED,
                template_context={
                    **shared_context,
                    "name": getattr(receiver_account.user_profile, "full_name", None) or "PocketPay user",
                    "sender": getattr(sender_account.user_profile, "full_name", None) or sender_account.account_number,
                },
                notification_type=NotificationType.TRANSACTION,
                notification_metadata={"transaction_id": transaction.transaction_id},
                send_email=True,
                send_push=True,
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

    def cancel_internal_transaction(self, tnx_id: str) -> TransactionTable:
        try:
            # 1. Finding transaction data (Locking for safety)
            transaction = self.db.query(TransactionTable).filter(
                TransactionTable.transaction_id == tnx_id
            ).with_for_update().first()

            if not transaction:
                raise HTTPException(status_code=404, detail="Transaction not found")

            # 2. Check the time (not more than 1 minute)
            now = datetime.now(timezone.utc)
            created_at = transaction.created_at
            if created_at.tzinfo is None:
                created_at = created_at.replace(tzinfo=timezone.utc)

            time_diff = (now - created_at).total_seconds()

            if time_diff > 60:
                raise HTTPException(
                    status_code=400,
                    detail="Cancellation time expired. You can only cancel within 1 minute."
                )

            # 3. Checking the status (only SUCCESS transactions can be canceled)
            if transaction.status == TransactionStatus.CANCELLED:
                raise HTTPException(status_code=400, detail="Transaction is already cancelled")

            if transaction.status != TransactionStatus.SUCCESS:
                raise HTTPException(status_code=400, detail="Only successful transactions can be cancelled")

            # 4. Reverting the sender's balance (returning money + service charge)
            sender_wallet = self.db.query(WalletTable).filter(
                WalletTable.user_id == transaction.sender_user_id
            ).with_for_update().first()

            if sender_wallet:
                revert_total = transaction.amount + (transaction.service_charge or Decimal("0"))
                sender_wallet.balance += revert_total
                sender_wallet.total_debits = (sender_wallet.total_debits or Decimal("0")) - revert_total
                sender_wallet.last_updated = TimezoneHelpers.utc6dhaka()

            # 5. Reverting the receiver's balance (if it was P2P or sent money)
            if transaction.receiver_user_id:
                receiver_wallet = self.db.query(WalletTable).filter(
                    WalletTable.user_id == transaction.receiver_user_id
                ).with_for_update().first()

                if receiver_wallet:
                    receiver_wallet.balance -= transaction.amount
                    receiver_wallet.total_credits = (receiver_wallet.total_credits or Decimal("0")) - transaction.amount
                    receiver_wallet.last_updated = TimezoneHelpers.utc6dhaka()

            # 6. Reverting admin profits
            if transaction.service_charge and transaction.service_charge > 0:
                self.__revert_profit(float(transaction.service_charge))

            # 7. Updating transaction status
            transaction.status = TransactionStatus.CANCELLED
            transaction.updated_at = TimezoneHelpers.utc6dhaka()

            self.db.commit()

            return GlobalResponse(
                success=True,
                message="Transaction cancelled and money refunded successfully",
                data={"transaction_id": tnx_id}
            )

        except HTTPException:
            self.db.rollback()
            raise

        except Exception as e:
            self.db.rollback()
            app_logger.error(e)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=String.SERVER_ERROR
            )

    def process_external_transaction(
        self,
        sender_account: AccountTable,
        sender_password: str,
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
            if not Hashing.verify_password(sender_password, sender_account.password_hash):
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail=String.INVALID_PASSWORD
                )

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
                raise HTTPException(
                    status_code=404,
                    detail="Sender's wallet not found"
                )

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
