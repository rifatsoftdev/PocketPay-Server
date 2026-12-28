from fastapi import HTTPException, Request, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List
from decimal import Decimal

from app.core.logger import app_logger

from app.constants import String, ENV
from app.models import BankTable, WalletTable, TransactionTable, AccountTable
from app.enums import ActivityStatus, NotificationType, TransactionDirection, TransactionStatus, TransactionType, TransactionMethod
from app.schema import GlobalResponse, BankListOutResponse, PocketToBankRequest, BankToPocketRequest
from app.utils import Helpers, Generators
from app.services.notification.notification_services import NotificationServices, NotificationData, NotificationEvent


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

    def get_banks(self) -> GlobalResponse:
        try:
            bill_categories: List[BankTable] = self.db.query(BankTable).filter(
                BankTable.status == ActivityStatus.ACTIVE
            ).all()

            if not bill_categories:
                raise HTTPException(status_code=404, detail="Banks not found")

            # Serialize using Pydantic v2
            bank_out = [BankListOutResponse.from_orm(p) for p in bill_categories]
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
            user_agent: str = self.request.headers.get("User-Agent")
            device_uuid: str = self.request.headers.get("X-Device-UUID")
            device_name: str = self.request.headers.get("X-Device-Name")
            device_type: str = self.request.headers.get("X-Device-Type")
            platform: str = self.request.headers.get("X-Platform")
            user: AccountTable = self.request.state.user


            amount: Decimal = payload.amount
            reference: str = payload.reference if payload.reference else "N/A"

            bank = self.db.query(BankTable).filter(
                BankTable.bank_id == payload.bank_id,
                BankTable.status == ActivityStatus.ACTIVE
            ).first()
            if not bank:
                raise HTTPException(status_code=404, detail="Bank not found")

            wallet = self.db.query(WalletTable).filter(WalletTable.user_id == user.user_id).first()
            if not wallet:
                raise HTTPException(status_code=404, detail=String.WALLET_NOT_FOUND)

            charge: list = ServiceCharges.service_charge(amount, ENV.SERVICE_CHARGE)  # [amount, charge, total]
            if wallet.balance < charge[2]:
                raise HTTPException(status_code=400, detail=String.INSUFFICIENT_BALANCE)

            transaction_id = Generators.generate_transaction_id()
            transaction = TransactionTable(
                transaction_id=transaction_id,
                transaction_type=TransactionType.WITHDRAW,
                method=PaymentMethods.BANK,
                sender_user_id=user.user_id,
                sender_account=user.phone_number,
                receiver_account=payload.bank_account,
                receiver_user_id=None,
                account_id=bank.bank_id,
                account_name=bank.bank_name,
                currency="BDT",
                amount=Decimal(str(charge[0])),
                service_charge=charge[1],
                reference=reference,
                direction=TransactionDirection.OUT,
                status=TransactionStatus.SUCCESS,
                meta_data={
                    "bank_account_name": payload.bank_account_name,
                    "bank_logo": bank.bank_logo
                }
            )
            self.db.add(transaction)
            self.db.flush()

            wallet.balance -= Decimal(str(charge[2]))
            wallet.last_updated = Helpers.utc6dhaka()

            notificationServices = NotificationServices(
                db=self.db,
                background_tasks=self.background_tasks
            )
            notificationServices.send_notification(
                NotificationData(
                    user_id=user.account_id,
                    template="transaction.withdraw",
                    context={
                        "amount": charge[0],
                        "account": bank.bank_name,
                        "service_charge": charge[1],
                        "total": charge[2],
                        "reference": reference,
                        "transaction_id": transaction_id,
                    },
                    noty_type=NotificationType.TRANSACTION,
                    push=True,
                    sms=False,
                    email=True
                )
            )

            self.db.commit()
            self.db.refresh(wallet)
            self.db.refresh(transaction)
            app_logger.info("Pocket-to-bank transfer completed: transaction_id=%s account_id=%s", transaction_id, user.account_id)

            return GlobalResponse(
                success=True,
                message="Pocket to bank transfer successful",
                data={
                    "transaction_id": transaction_id,
                    "amount": float(amount),
                    "status": TransactionStatus.SUCCESS.value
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
            amount: Decimal = payload.amount
            reference: str = payload.reference if payload.reference else "N/A"

            user_agent: str = self.request.headers.get("User-Agent")
            device_uuid: str = self.request.headers.get("X-Device-UUID")
            device_name: str = self.request.headers.get("X-Device-Name")
            device_type: str = self.request.headers.get("X-Device-Type")
            platform: str = self.request.headers.get("X-Platform")
            user: AccountTable = self.request.state.user


            bank = self.db.query(BankTable).filter(
                BankTable.bank_id == payload.bank_id,
                BankTable.status == ActivityStatus.ACTIVE
            ).first()
            if not bank:
                raise HTTPException(status_code=404, detail="Bank not found")

            wallet = self.db.query(WalletTable).filter(WalletTable.user_id == user.user_id).first()
            if not wallet:
                raise HTTPException(status_code=404, detail=String.WALLET_NOT_FOUND)

            transaction_id = Generators.generate_transaction_id()
            transaction = TransactionTable(
                transaction_id=transaction_id,
                transaction_type=TransactionType.DEPOSIT,
                method=PaymentMethods.BANK,
                sender_user_id=user.user_id,
                sender_account=payload.bank_account,
                receiver_account=user.phone_number,
                receiver_user_id=user.user_id,
                account_id=bank.bank_id,
                account_name=bank.bank_name,
                currency="BDT",
                amount=Decimal(str(amount)),
                service_charge=Decimal("0.00"),
                reference=reference,
                direction=TransactionDirection.IN,
                status=TransactionStatus.SUCCESS,
                meta_data={
                    "bank_account_name": payload.bank_account_name,
                    "bank_logo": bank.bank_logo
                }
            )
            self.db.add(transaction)
            self.db.flush()

            wallet.balance += Decimal(str(amount))
            wallet.last_updated = Helpers.utc6dhaka()

            notificationServices = NotificationServices(
                db=self.db,
                background_tasks=self.background_tasks
            )
            notificationServices.send_notification(
                NotificationData(
                    user_id=user.account_id,
                    template="transaction.deposit",
                    context={
                        "amount": amount,
                        "sender": bank.bank_name,
                        "reference": reference,
                        "transaction_id": transaction_id,
                    },
                    noty_type=NotificationType.TRANSACTION,
                    push=True,
                    sms=False,
                    email=True
                )
            )

            self.db.commit()
            self.db.refresh(wallet)
            self.db.refresh(transaction)
            app_logger.info("Bank-to-pocket transfer completed: transaction_id=%s account_id=%s", transaction_id, user.account_id)

            return GlobalResponse(
                success=True,
                message="Bank to pocket transfer successful",
                data={
                    "transaction_id": transaction_id,
                    "amount": float(amount),
                    "status": TransactionStatus.SUCCESS.value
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


