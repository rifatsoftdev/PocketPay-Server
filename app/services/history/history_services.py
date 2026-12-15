from fastapi import HTTPException, Request, BackgroundTasks, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session
from sqlalchemy import or_
from decimal import Decimal

from app.constants import String, AnsiColor
from app.enums import TransactionType, PaymentMethods, TransactionDirection, TransactionStatus, NotificationType
from app.schema import SessionUserResponse, GlobalResponse
from app.models import DevTable, NotificationTable, AccountTable, TransactionTable
from app.utils import Generators, Helpers

from app.services.auth.user_verification import UserVerificationService
from app.services.notification.noticication_services import NotificationServices, NotificationData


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
    

            
            # Fetch sorted transactions (LIMIT 100 each)
            sent_list = (
                self.db.query(TransactionTable)
                .filter(TransactionTable.sender_account_id == user.account_id)
                .order_by(TransactionTable.created_at.desc())
                .limit(100)
                .all()
            )

            received_list = (
                self.db.query(TransactionTable)
                .filter(TransactionTable.receiver_account_id == user.account_id)
                .order_by(TransactionTable.created_at.desc())
                .limit(100)
                .all()
            )

            # Two Pointer Merge
            i = j = 0
            merged = []

            while len(merged) < 100 and i < len(sent_list) and j < len(received_list):
                if sent_list[i].created_at > received_list[j].created_at:
                    merged.append(sent_list[i])
                    i += 1
                else:
                    merged.append(received_list[j])
                    j += 1

            while len(merged) < 100 and i < len(sent_list):
                merged.append(sent_list[i])
                i += 1

            while len(merged) < 100 and j < len(received_list):
                merged.append(received_list[j])
                j += 1

            # ===== Serialize for JSON =====
            transactions = []
            tx: TransactionTable

            for tx in merged:
                transactions.append({
                    "transaction_id": tx.transaction_id,
                    "transaction_type": tx.transaction_type.value,
                    "method": tx.method.value,
                    "sender_user_id": tx.sender_user_id,
                    "receiver_user_id": tx.receiver_user_id,
                    "sender_account": tx.sender_account,
                    "receiver_account": tx.receiver_account,
                    "currency": tx.currency,
                    "amount": float(tx.amount),
                    "service_charge": float(tx.service_charge),
                    "reference": tx.reference,
                    "direction": tx.direction.value,
                    "status": tx.status.value,
                    "created_at": tx.created_at.isoformat()
                })
            # print(transactions)

            return GlobalResponse(
                success=True,
                status="success",
                message="Last 100 transactions fetched successfully",
                data={
                    "transactions": transactions
                }
            )

        except HTTPException:
            raise

        except Exception as e:
            print(f"{AnsiColor.RED}ERROR{AnsiColor.RESET}:     {e}")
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
            print(f"{AnsiColor.RED}INFO{AnsiColor.RESET}:     {e}")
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

            return GlobalResponse(
                success=True,
                message="Transaction fetched successfully",
                data={
                    "transaction_id": tx.transaction_id,
                    "transaction_type": tx.transaction_type.value,
                    "method": tx.method.value,
                    "sender_user_id": tx.sender_account_id,
                    "receiver_user_id": tx.receiver_account_id,
                    "receiver_account": tx.amount,
                    "currency": tx.currency,
                    "amount": float(tx.amount) if tx.amount is not None else None,
                    "service_charge": float(tx.service_charge) if tx.service_charge is not None else None,
                    "reference": tx.reference,
                    # "direction": tx.direction.value,
                    "status": tx.status.value,
                    "created_at": tx.created_at.isoformat() if tx.created_at else None
                }
            )

        except HTTPException:
            raise

        except Exception as e:
            print(f"{AnsiColor.RED}INFO{AnsiColor.RESET}:     {e}")
            raise HTTPException(status_code=500, detail=String.SERVER_ERROR)

    def all_session(self) -> GlobalResponse:
            try:
                user_agent: str = self.request.headers.get("User-Agent")
                device_uuid: str = self.request.headers.get("X-Device-UUID")
                device_name: str = self.request.headers.get("X-Device-Name")
                device_type: str = self.request.headers.get("X-Device-Type")
                platform: str = self.request.headers.get("X-Platform")
                user: AccountTable = self.request.state.user
                
                sessions = [
                    SessionUserResponse.model_validate(session)
                    for session in user.sessions
                ]
                
                return GlobalResponse(
                    success=True,
                    message="All transactions fetched successfully",
                    data={
                        "session": sessions
                    }
                )
            
            except HTTPException:
                raise
    
            except Exception as e:
                print(f"{AnsiColor.RED}INFO{AnsiColor.RESET}:     {e}")
                raise HTTPException(status_code=500, detail=String.SERVER_ERROR)