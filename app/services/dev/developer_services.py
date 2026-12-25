from fastapi import HTTPException, Request, BackgroundTasks, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session
from sqlalchemy import or_
from decimal import Decimal

from app.core.logger import app_logger

from app.constants import String
from app.enums import TransactionType, TransactionMethod, TransactionDirection, TransactionStatus, NotificationType
from app.schema import PaymentRequest, GlobalResponse
from app.models import DevTable, BackupTwoFactorTable, WalletTable, TransactionTable, AccountTable
from app.utils import Generators, TimezoneHelpers

from app.services.auth.user_verification import UserVerificationService
from app.services.notification.noticication_services import NotificationServices, NotificationData
# from app.router.websocket_router import check_online_user


class DeveloperServices:
    def __init__(
        self,
        db: Session,
        background_tasks: BackgroundTasks,
        request: Request,
    ):
        self.db = db
        self.background_tasks = background_tasks
        self.request = request

    def auto_payment(self, payload: PaymentRequest):
        try:
            if payload.amount <= 0:
                raise HTTPException(status_code=400, detail="Invalid amount")

            developer = self.db.query(DevTable).filter(
                DevTable.account_id == payload.user_id,
                DevTable.api_key == payload.api_key,
                DevTable.secret_key == payload.secret_key,
                DevTable.status == True
            ).first()

            if not developer:
                raise HTTPException(status_code=403, detail="Invalid developer credentials")

            dev_user = self.db.query(BackupTwoFactorTable).filter(
                BackupTwoFactorTable.account_id == payload.user_id
            ).first()

            if not dev_user:
                raise HTTPException(status_code=404, detail="Developer user not found")

            account = payload.user_account
            conditions = [
                BackupTwoFactorTable.phone_number == account,
                BackupTwoFactorTable.email_address == account,
                BackupTwoFactorTable.account_id == account
            ]
            if account.startswith("880") and len(account) > 3:
                conditions.append(BackupTwoFactorTable.phone_number == account[3:])

            payer = self.db.query(BackupTwoFactorTable).filter(or_(*conditions)).first()

            if not payer:
                raise HTTPException(status_code=404, detail=String.USER_NOT_FOUND)

            if payer.account_id == dev_user.account_id:
                raise HTTPException(status_code=400, detail="Sender and receiver cannot be same")

            payer_wallet = self.db.query(WalletTable).filter(
                WalletTable.account_id == payer.account_id
            ).first()

            dev_wallet = self.db.query(WalletTable).filter(
                WalletTable.account_id == dev_user.account_id
            ).first()

            if not payer_wallet or not dev_wallet:
                raise HTTPException(status_code=404, detail=String.WALLET_NOT_FOUND)

            amount = Decimal(str(payload.amount))
            if payer_wallet.available_balance < amount:
                raise HTTPException(status_code=400, detail=String.INSUFFICIENT_BALANCE)

            transaction_id = Generators.generate_transaction_id()

            sender_account = payer.country_code + payer.phone_number if payer.phone_number else (payer.email_address or payer.user_id)
            receiver_account = dev_user.country_code + dev_user.phone_number if dev_user.phone_number else (dev_user.email_address or dev_user.user_id)

            transaction = TransactionTable(
                transaction_id=transaction_id,
                transaction_type=TransactionType.SENDMONEY,
                method=PaymentMethods.WALLET,
                sender_user_id=payer.account_id,
                sender_account=sender_account,
                receiver_user_id=dev_user.account_id,
                receiver_account=receiver_account,
                account_id=None,
                account_name=None,
                currency="BDT",
                amount=amount,
                service_charge=Decimal("0"),
                reference=payload.refarence or "N/A",
                meta_data={
                    "developer_user_id": dev_user.account_id,
                    "developer_api_key": developer.api_key
                },
                direction=TransactionDirection.DEBIT,
                status=TransactionStatus.SUCCESS
            )

            self.db.add(transaction)
            self.db.flush()

            payer_wallet.available_balance -= amount
            payer_wallet.last_updated = TimezoneHelpers.utcnow()

            dev_wallet.available_balance += amount
            dev_wallet.last_updated = TimezoneHelpers.utcnow()

            # Notify the Payer
            notificationServices = NotificationServices(
                db=self.db,
                background_tasks=self.background_tasks
            )
            notificationServices.send_notification(
                NotificationData(
                    user_id=payer.account_id,
                    template="transaction.payment",
                    context={
                        "amount": amount,
                        "receiver": receiver_account,
                    "provider": dev_user.account_id,
                        "reference": payload.refarence or "N/A",
                        "transaction_id": transaction_id,
                    },
                    noty_type=NotificationType.DEFAULT,
                    email=False,
                    sms=False,
                    push=True,
                )
            )

            self.db.commit()
            self.db.refresh(transaction)
            app_logger.info("Developer payment completed: transaction_id=%s developer_id=%s", transaction_id, dev_user.account_id)

            # Notify Developer via WebSocket
            self.background_tasks.add_task(
                DeveloperServices.send_dev_event,
                dev_user.user_id,
                {
                    "event": "payment_success",
                    "transaction_id": transaction_id,
                    "amount": float(amount),
                    "currency": "BDT",
                    "status": TransactionStatus.SUCCESS.value,
                    "reference": payload.refarence,
                    "payer_user_id": payer.user_id,
                    "payer_account": sender_account,
                    "created_at": transaction.created_at.isoformat() if transaction.created_at else None
                }
            )

            return GlobalResponse(
                success=True,
                message="Payment successful",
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
            app_logger.exception("Developer automatic payment failed")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=String.SERVER_ERROR
            )

    async def dev_connect(self, websocket: WebSocket, user_id: str):
        api_key = websocket.query_params.get("api_key")
        secret_key = websocket.query_params.get("secret_key")

        if not api_key or not secret_key:
            await websocket.close(code=1008)
            return

        try:
            developer = self.db.query(DevTable).filter(
                DevTable.user_id == user_id,
                DevTable.api_key == api_key,
                DevTable.secret_key == secret_key,
                DevTable.status == True
            ).first()

            if not developer:
                await websocket.close(code=1008)
                return

            await websocket.accept()
            DeveloperServices.developer_connections[user_id] = websocket
            app_logger.info("Developer websocket connected: user_id=%s", user_id)

            try:
                while True:
                    await websocket.receive_text()

            except WebSocketDisconnect:
                DeveloperServices.developer_connections.pop(user_id, None)
                app_logger.info("Developer websocket disconnected: user_id=%s", user_id)

        except Exception as e:
            DeveloperServices.developer_connections.pop(user_id, None)
            app_logger.exception("Developer websocket connection failed")

            try:
                await websocket.close(code=1011)
            except Exception:
                pass

    def request_developer(self):
        try:
            user_agent: str = self.request.headers.get("User-Agent")
            device_uuid: str = self.request.headers.get("X-Device-UUID")
            device_name: str = self.request.headers.get("X-Device-Name")
            device_type: str = self.request.headers.get("X-Device-Type")
            platform: str = self.request.headers.get("X-Platform")
            user: AccountTable = self.request.state.user

            existing: DevTable = user.developer_credentials

            if existing:
                message = "Developer already approved" if existing.status else "Developer request pending"
                return GlobalResponse(
                    success=True,
                    message=message,
                    data={
                        "api_key": existing.api_key,
                        "secret_key": existing.secret_key,
                        "status": existing.status
                    }
                )

            api_key = Generators.generate_id("dev")
            secret_key = "DEVSEC" + Generators.generate_id("dev")

            dev = DevTable(
                account_id=user.account_id,
                api_key=api_key,
                secret_key=secret_key,
                status=False
            )
            self.db.add(dev)
            self.db.commit()
            self.db.refresh(dev)
            app_logger.info("Developer access requested: account_id=%s", user.account_id)

            return GlobalResponse(
                success=True,
                message="Developer request submitted",
                data={
                    "api_key": dev.api_key,
                    "secret_key": dev.secret_key,
                    "status": dev.status
                }
            )

        except HTTPException:
            raise

        except Exception as e:
            self.db.rollback()
            app_logger.exception("Developer request creation failed")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=String.SERVER_ERROR
            )

    def cancel_developer(self):
        try:
            user_agent: str = self.request.headers.get("User-Agent")
            device_uuid: str = self.request.headers.get("X-Device-UUID")
            device_name: str = self.request.headers.get("X-Device-Name")
            device_type: str = self.request.headers.get("X-Device-Type")
            platform: str = self.request.headers.get("X-Platform")
            user: AccountTable = self.request.state.user

            dev: DevTable = user.developer_credentials

            if not dev:
                raise HTTPException(status_code=404, detail="Developer request not found")

            dev.status = False
            # dev.updated_at = TimezoneHelpers.utcnow()
            self.db.commit()
            self.db.refresh(dev)
            app_logger.info("Developer access disabled: account_id=%s", user.account_id)

            return GlobalResponse(
                success=True,
                message="Developer request cancelled",
                data={
                    "api_key": dev.api_key,
                    "secret_key": dev.secret_key,
                    "status": dev.status
                }
            )

        except HTTPException:
            raise

        except Exception as e:
            self.db.rollback()
            app_logger.exception("Developer request cancellation failed")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=String.SERVER_ERROR
            )



