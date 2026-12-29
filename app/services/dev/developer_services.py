from fastapi import HTTPException, Request, BackgroundTasks, WebSocket, WebSocketDisconnect, status
from sqlalchemy.orm import Session
from sqlalchemy import or_
from decimal import Decimal
from typing import Optional

from app.core.logger import app_logger

from app.constants import String
from app.enums import TransactionType, TransactionMethod, TransactionStatus, NotificationType
from app.schema import PaymentRequest, GlobalResponse
from app.schema.dev_schema import DeveloperRequest, DeveloperPasswordConfirm, DeveloperAppUpdate, DeveloperReviewRequest
from app.models import DevTable, BackupTwoFactorTable, WalletTable, TransactionTable, AccountTable
from app.utils import Generators, TimezoneHelpers, Hashing
from admin.enums import AdminRole

from app.services.auth.user_verification import UserVerificationService
from app.services.notification.notification_services import NotificationServices, NotificationData, NotificationEvent


class DeveloperServices:
    developer_connections: dict[str, WebSocket] = {}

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
                DevTable.status.is_(True),
                DevTable.request_status == "approved",
                DevTable.expires_at > TimezoneHelpers.utcnow(),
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

            sender_account = payer.country_code + payer.phone_number if payer.phone_number else (payer.email_address or payer.account_id)
            receiver_account = dev_user.country_code + dev_user.phone_number if dev_user.phone_number else (dev_user.email_address or dev_user.account_id)

            transaction = TransactionTable(
                transaction_id=transaction_id,
                transaction_type=TransactionType.SEND_MONEY,
                method=TransactionMethod.INTERNAL,
                sender_account_id=payer.account_id,
                receiver_account_id=dev_user.account_id,
                currency="BDT",
                amount=amount,
                service_charge=Decimal("0"),
                reference=payload.reference or "N/A",
                meta_data={
                    "developer_user_id": dev_user.account_id,
                    "developer_api_key": developer.api_key
                },
                status=TransactionStatus.SUCCESS
            )

            self.db.add(transaction)
            self.db.flush()

            payer_wallet.available_balance -= amount
            payer_wallet.total_debits = (payer_wallet.total_debits or Decimal("0")) + amount
            payer_wallet.last_updated = TimezoneHelpers.utcnow()

            dev_wallet.available_balance += amount
            dev_wallet.total_credits = (dev_wallet.total_credits or Decimal("0")) + amount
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
                        "reference": payload.reference or "N/A",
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
                dev_user.account_id,
                {
                    "event": "payment_success",
                    "transaction_id": transaction_id,
                    "amount": float(amount),
                    "currency": "BDT",
                    "status": TransactionStatus.SUCCESS.value,
                    "reference": payload.reference,
                    "payer_user_id": payer.account_id,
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
                DevTable.account_id == user_id,
                DevTable.api_key == api_key,
                DevTable.secret_key == secret_key,
                DevTable.status.is_(True),
                DevTable.request_status == "approved",
                DevTable.expires_at > TimezoneHelpers.utcnow(),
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

    @staticmethod
    async def send_dev_event(account_id: str, event: dict):
        websocket = DeveloperServices.developer_connections.get(account_id)
        if websocket is None:
            return
        try:
            await websocket.send_json(event)
        except Exception:
            DeveloperServices.developer_connections.pop(account_id, None)

    def _current_user(self) -> AccountTable:
        authenticated_user = getattr(self.request.state, "user", None)
        if authenticated_user is None:
            raise HTTPException(status_code=401, detail=String.USER_NOT_FOUND)
        user = self.db.query(AccountTable).filter(
            AccountTable.account_id == authenticated_user.account_id
        ).one_or_none()
        if user is None:
            raise HTTPException(status_code=404, detail=String.USER_NOT_FOUND)
        return user

    @staticmethod
    def _app_data(dev: DevTable) -> dict:
        return {
            "dev_id": dev.dev_id,
            "app_name": dev.app_name,
            "description": dev.description,
            "website_url": dev.website_url,
            "callback_url": dev.callback_url,
            "scopes": dev.scopes or [],
            "environment": dev.environment,
            "request_status": dev.request_status,
            "status": dev.status,
            "rejection_reason": dev.rejection_reason,
            "created_at": dev.created_at,
            "updated_at": dev.updated_at,
            "expires_at": dev.expires_at,
        }

    def request_developer(self, payload: DeveloperRequest):
        try:
            user = self._current_user()
            if not user.password_hash or not Hashing.verify_password(payload.user_password, user.password_hash):
                raise HTTPException(status_code=401, detail="Invalid password")

            dev = DevTable(
                dev_id=Generators.generate_id("devapp"),
                account_id=user.account_id,
                app_name=payload.app_name.strip(),
                description=payload.description.strip(),
                website_url=payload.website_url,
                callback_url=payload.callback_url,
                environment=payload.environment,
                scopes=payload.scopes,
                request_status="pending",
                status=False,
            )
            self.db.add(dev)
            self.db.commit()
            self.db.refresh(dev)
            app_logger.info("Developer request submitted: account_id=%s dev_id=%s", user.account_id, dev.dev_id)

            return GlobalResponse(
                success=True,
                message="Developer request submitted",
                data=self._app_data(dev),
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

    def list_developer_apps(self):
        user = self._current_user()
        apps = self.db.query(DevTable).filter(
            DevTable.account_id == user.account_id
        ).order_by(DevTable.created_at.desc()).all()
        return GlobalResponse(success=True, message="Developer apps fetched", data={
            "apps": [self._app_data(app) for app in apps]
        })

    def reveal_credentials(self, dev_id: str, payload: DeveloperPasswordConfirm):
        user = self._current_user()
        if not user.password_hash or not Hashing.verify_password(payload.user_password, user.password_hash):
            raise HTTPException(status_code=401, detail="Invalid password")
        dev = self.db.query(DevTable).filter(
            DevTable.dev_id == dev_id,
            DevTable.account_id == user.account_id,
            DevTable.request_status == "approved",
            DevTable.status.is_(True),
        ).one_or_none()
        if not dev:
            raise HTTPException(status_code=404, detail="Active developer app not found")
        return GlobalResponse(success=True, message="Credentials verified", data={
            "dev_id": dev.dev_id, "api_key": dev.api_key, "secret_key": dev.secret_key
        })

    def update_developer_app(self, dev_id: str, payload: DeveloperAppUpdate):
        user = self._current_user()
        dev = self.db.query(DevTable).filter(
            DevTable.dev_id == dev_id, DevTable.account_id == user.account_id
        ).one_or_none()
        if not dev:
            raise HTTPException(status_code=404, detail="Developer app not found")
        if dev.request_status != "pending":
            raise HTTPException(status_code=409, detail="Only pending requests can be edited")
        for field, value in payload.model_dump(exclude_unset=True).items():
            setattr(dev, field, value.strip() if isinstance(value, str) and field in {"app_name", "description"} else value)
        self.db.commit()
        self.db.refresh(dev)
        return GlobalResponse(success=True, message="Developer request updated", data=self._app_data(dev))

    def disable_developer(self, dev_id: str):
        user = self._current_user()
        dev = self.db.query(DevTable).filter(
            DevTable.dev_id == dev_id, DevTable.account_id == user.account_id
        ).one_or_none()
        if not dev:
            raise HTTPException(status_code=404, detail="Developer app not found")
        dev.status = False
        dev.request_status = "revoked"
        dev.updated_at = TimezoneHelpers.utcnow()
        self.db.commit()
        return GlobalResponse(success=True, message="Developer app disabled", data=self._app_data(dev))

    def remove_developer(self, dev_id: str):
        user = self._current_user()
        dev = self.db.query(DevTable).filter(
            DevTable.dev_id == dev_id, DevTable.account_id == user.account_id
        ).one_or_none()
        if not dev:
            raise HTTPException(status_code=404, detail="Developer app not found")
        self.db.delete(dev)
        self.db.commit()
        return GlobalResponse(success=True, message="Developer app removed", data={"dev_id": dev_id})

    def admin_list_developer_requests(self, request_status: Optional[str] = None):
        admin = getattr(self.request.state, "admin", None)
        if admin is None:
            raise HTTPException(status_code=401, detail="Admin authentication required")
        query = self.db.query(DevTable)
        if request_status:
            query = query.filter(DevTable.request_status == request_status)
        apps = query.order_by(DevTable.created_at.desc()).all()
        return GlobalResponse(success=True, message="Developer requests fetched", data={
            "requests": [{**self._app_data(app), "account_id": app.account_id} for app in apps]
        })

    def admin_update_developer(self, dev_id: str, payload: DeveloperAppUpdate):
        self._require_developer_admin()
        dev = self.db.query(DevTable).filter(DevTable.dev_id == dev_id).one_or_none()
        if not dev:
            raise HTTPException(status_code=404, detail="Developer request not found")
        for field, value in payload.model_dump(exclude_unset=True).items():
            setattr(dev, field, value)
        dev.updated_at = TimezoneHelpers.utcnow()
        self.db.commit()
        self.db.refresh(dev)
        return GlobalResponse(success=True, message="Developer request edited", data=self._app_data(dev))

    def admin_review_developer(self, dev_id: str, payload: DeveloperReviewRequest):
        self._require_developer_admin()
        dev = self.db.query(DevTable).filter(DevTable.dev_id == dev_id).one_or_none()
        if not dev:
            raise HTTPException(status_code=404, detail="Developer request not found")
        if dev.request_status != "pending":
            raise HTTPException(status_code=409, detail="Only pending requests can be reviewed")
        dev.request_status = payload.request_status
        dev.reviewed_at = TimezoneHelpers.utcnow()
        admin = getattr(self.request.state, "admin", None)
        dev.reviewed_by = admin.admin_id if admin else None
        dev.rejection_reason = payload.rejection_reason if payload.request_status == "rejected" else None
        if payload.request_status == "approved":
            dev.api_key = Generators.generate_id("dev")
            dev.secret_key = "DEVSEC" + Generators.generate_id("dev")
            dev.status = True
        else:
            dev.status = False
        dev.updated_at = TimezoneHelpers.utcnow()
        self.db.commit()
        self.db.refresh(dev)
        app_logger.info("Developer request reviewed: dev_id=%s status=%s", dev_id, dev.request_status)
        return GlobalResponse(success=True, message="Developer request reviewed", data=self._app_data(dev))

    def _require_developer_admin(self):
        admin = getattr(self.request.state, "admin", None)
        if admin is None:
            raise HTTPException(status_code=401, detail="Admin authentication required")
        role = admin.role.value if hasattr(admin.role, "value") else admin.role
        if role not in {AdminRole.MODERATOR.value, AdminRole.SUPER_ADMIN.value}:
            raise HTTPException(status_code=403, detail="Moderator or super admin role required")

