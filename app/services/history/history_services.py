from fastapi import HTTPException, Request, BackgroundTasks, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session
from sqlalchemy import or_
from decimal import Decimal

from app.constants import String
from app.core.logger import app_logger
from app.enums import TransactionType, TransactionMethod, TransactionDirection, TransactionStatus, NotificationType
from app.schema import SessionUserResponse, GlobalResponse
from app.models import DevTable, NotificationTable, AccountTable, TransactionTable
from app.utils import Generators, Helpers

from app.services.auth.user_verification import UserVerificationService
from app.services.notification.notification_services import NotificationServices, NotificationData, NotificationEvent


class HistoryServices:
    def __init__(
        self,
        db: Session,
        background_tasks: BackgroundTasks,
        request: Request,
    ):
        self.db = db
        self.background_tasks = background_tasks
        self.request = request
    
    def all_transactions(self) -> GlobalResponse:
        try:
            user_agent: str = self.request.headers.get("User-Agent")
            device_uuid: str = self.request.headers.get("X-Device-UUID")
            device_name: str = self.request.headers.get("X-Device-Name")
            device_type: str = self.request.headers.get("X-Device-Type")
            platform: str = self.request.headers.get("X-Platform")
            user: AccountTable = self.request.state.user
    

            
            # A transaction can have either wallet side unset for external flows.
            # Query both sides together so each matching transaction is returned once.
            transactions = (
                self.db.query(TransactionTable)
                .filter(or_(
                    TransactionTable.sender_account_id == user.account_id,
                    TransactionTable.receiver_account_id == user.account_id,
                ))
                .order_by(TransactionTable.created_at.desc())
                .limit(100)
                .all()
            )

            transaction_responses = []
            for tx in transactions:
                metadata = tx.meta_data or {}
                is_sender = tx.sender_account_id == user.account_id
                sender_account = (
                    tx.sender_wallet.user_account.account_number
                    if tx.sender_wallet and tx.sender_wallet.user_account else None
                )
                receiver_account = (
                    tx.receiver_wallet.user_account.account_number
                    if tx.receiver_wallet and tx.receiver_wallet.user_account else None
                )
                # External transactions have no receiver wallet; expose the destination
                # captured in the new transaction table's metadata.
                if receiver_account is None:
                    receiver_account = metadata.get("external_account")

                transaction_responses.append({
                    "transaction_id": tx.transaction_id,
                    "transaction_type": tx.transaction_type.value if tx.transaction_type else None,
                    "method": tx.method.value if tx.method else None,
                    "sender_user_id": tx.sender_account_id,
                    "receiver_user_id": tx.receiver_account_id,
                    "sender_account": sender_account,
                    "receiver_account": receiver_account,
                    "currency": tx.currency,
                    "amount": float(tx.amount) if tx.amount is not None else None,
                    "service_charge": float(tx.service_charge or 0),
                    "reference": tx.reference,
                    "meta_data": metadata,
                    "status": tx.status.value if tx.status else None,
                    "direction": "debit" if is_sender else "credit",
                    "created_at": tx.created_at.isoformat() if tx.created_at else None,
                })
            app_logger.debug("User transaction history retrieved: account_id=%s count=%s", user.account_id, len(transaction_responses))

            return GlobalResponse(
                success=True,
                status="success",
                message="Last 100 transactions fetched successfully",
                data={
                    "transactions": transaction_responses
                }
            )

        except HTTPException:
            raise

        except Exception as e:
            app_logger.exception("Transaction history retrieval failed")
            raise HTTPException(status_code=500, detail=String.SERVER_ERROR)

    def all_notifications(self) -> GlobalResponse:
        try:
            user_agent: str = self.request.headers.get("User-Agent")
            device_uuid: str = self.request.headers.get("X-Device-UUID")
            device_name: str = self.request.headers.get("X-Device-Name")
            device_type: str = self.request.headers.get("X-Device-Type")
            platform: str = self.request.headers.get("X-Platform")
            user: AccountTable = self.request.state.user
            
            notifications_list = []
            noti: NotificationTable
            

            for noti in user.notifications:
                notifications_list.append({
                    "id": noti.notification_id,
                    "type": noti.type,
                    "title": noti.title,
                    "body": noti.body,
                    "img_url": noti.img_url,
                    "created_at": noti.created_at.isoformat() if noti.created_at else None,
                    "is_read": noti.is_read
                })
            app_logger.debug("User notification history retrieved: account_id=%s count=%s", user.account_id, len(notifications_list))

            return GlobalResponse(
                success=True,
                message="All transactions fetched successfully",
                data={
                    "notifications": notifications_list[::-1]
                }
            )
        
        except HTTPException:
            raise

        except Exception as e:
            app_logger.exception("Notification history retrieval failed")
            raise HTTPException(status_code=500, detail=String.SERVER_ERROR)

    def transaction_details(self, transaction_id: str) -> GlobalResponse:
        try:
            user_agent: str = self.request.headers.get("User-Agent")
            device_uuid: str = self.request.headers.get("X-Device-UUID")
            device_name: str = self.request.headers.get("X-Device-Name")
            device_type: str = self.request.headers.get("X-Device-Type")
            platform: str = self.request.headers.get("X-Platform")
            user: AccountTable = self.request.state.user

            tx: TransactionTable = self.db.query(TransactionTable).filter(
                TransactionTable.transaction_id == transaction_id
            ).first()

            if not tx:
                raise HTTPException(
                    status_code=404,
                    detail="Transaction not found"
                )
            app_logger.debug("User transaction detail retrieved: account_id=%s transaction_id=%s", user.account_id, transaction_id)

            return GlobalResponse(
                success=True,
                message="Transaction fetched successfully",
                data={
                    "transaction_id": tx.transaction_id,
                    "transaction_type": tx.transaction_type.value,
                    "method": tx.method.value,
                    "sender_user_id": tx.sender_account_id,
                    "receiver_user_id": tx.receiver_account_id,
                    "sender_account": (
                        tx.sender_wallet.user_account.account_number
                        if tx.sender_wallet and tx.sender_wallet.user_account else None
                    ),
                    "receiver_account": (
                        tx.receiver_wallet.user_account.account_number
                        if tx.receiver_wallet and tx.receiver_wallet.user_account else None
                    ),
                    "currency": tx.currency,
                    "amount": float(tx.amount) if tx.amount is not None else None,
                    "service_charge": float(tx.service_charge or 0),
                    "reference": tx.reference,
                    # "direction": tx.direction.value,
                    "status": tx.status.value,
                    "created_at": tx.created_at.isoformat() if tx.created_at else None
                }
            )

        except HTTPException:
            raise

        except Exception as e:
            app_logger.exception("Transaction detail retrieval failed")
            raise HTTPException(status_code=500, detail=String.SERVER_ERROR)

    
