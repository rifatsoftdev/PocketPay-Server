import os, json

from datetime import datetime, timezone
from fastapi import BackgroundTasks, HTTPException, Request, status
from sqlalchemy.orm import Session
from sqlalchemy import or_, func
from decimal import Decimal

from app.core.logger import app_logger
from app.constants import AnsiColor, String
from app.utils import Generators, Helpers, TimezoneHelpers
from app.enums import ActivityStatus, TransactionMethod, TransactionDirection, TransactionStatus, TransactionType
from app.models import MobileOperatorTable, TransactionTable, AccountTable, WalletTable
from app.schema import GlobalResponse, MobileRechargeRequest, SendMoneyRequest

from app.services.transaction.transaction_service import TransactionService
from app.services.notification.notification_services import NotificationServices, NotificationData, NotificationEvent
from app.services.transaction.service_charge import ServiceChargeService


class BalanceData:
    def __init__(self, balance: str, currency: str, last_updated: str):
        self.balance: str = balance
        self.currency: str = currency
        self.last_updated: str = last_updated


class ServiceChargeData:
    def __init__(self, amount: Decimal, charge: Decimal, total: Decimal):
        self.amount = amount
        self.charge = charge
        self.total = total


class WalletService:
    def __init__(
        self,
        db: Session,
        background_tasks: BackgroundTasks,
        request: Request
    ):
        self.db = db
        self.background_tasks = background_tasks
        self.request = request

    def get_balance(self) -> GlobalResponse:
        user_agent: str = self.request.headers.get("User-Agent")
        device_uuid: str = self.request.headers.get("X-Device-UUID")
        device_name: str = self.request.headers.get("X-Device-Name")
        device_type: str = self.request.headers.get("X-Device-Type")
        platform: str = self.request.headers.get("X-Platform")
        user: AccountTable = self.request.state.user

        wallet: WalletTable = user.wallet

        return GlobalResponse(
            success=True,
            message="Balance retrieved successfully",
            data={
                "balance": wallet.available_balance,
                "currency": wallet.currency,
                "last_updated": wallet.last_updated.isoformat() if wallet.last_updated else None
            }
        )
    
    @staticmethod
    def _phone_lookup_values(phone: str) -> set[str]:
        phone = (phone or "").strip()

        compact_phone = "".join(
            char for char in phone if char.isdigit() or char == "+"
        )

        values = {phone, compact_phone}
        if compact_phone.startswith("+"):
            values.add(compact_phone[1:])

        digits_only = "".join(char for char in compact_phone if char.isdigit())
        if digits_only:
            values.add(digits_only)

        for country_code in ("880", "91"):
            if digits_only.startswith(country_code) and len(digits_only) > len(country_code):
                local_number = digits_only[len(country_code):]
                values.add(local_number)
                values.add(f"0{local_number}")

        return {value for value in values if value}

    def send_money(
        self,
        payload: SendMoneyRequest
    ) -> GlobalResponse:
        try:
            user_agent: str = self.request.headers.get("User-Agent")
            device_uuid: str = self.request.headers.get("X-Device-UUID")
            device_name: str = self.request.headers.get("X-Device-Name")
            device_type: str = self.request.headers.get("X-Device-Type")
            platform: str = self.request.headers.get("X-Platform")
            user: AccountTable = self.request.state.user

            recipient_account: str = payload.recipient_phone
            recipient_lookup_values = self._phone_lookup_values(recipient_account)
            amount = Decimal(payload.amount)
            reference: str = payload.reference if payload.reference else "N/A"
            

            combined_phone = (
                func.coalesce(AccountTable.country_code, "")
                + func.coalesce(AccountTable.phone_number, "")
            )
            combined_phone_without_plus = func.replace(combined_phone, "+", "")

            receiver_filters = [
                AccountTable.phone_number.in_(recipient_lookup_values),
                combined_phone.in_(recipient_lookup_values),
                combined_phone_without_plus.in_(recipient_lookup_values),
                AccountTable.email_address == recipient_account,
                AccountTable.account_id == recipient_account
            ]

            receiver: AccountTable = self.db.query(AccountTable).filter(
                or_(*receiver_filters)
            ).first()

            if not receiver:
                raise HTTPException(
                    status_code=404,
                    detail="Receiver not found"
                )

            transactionService = TransactionService(
                db=self.db,
                background_tasks=self.background_tasks,
                request=self.request
            )

            transaction: TransactionTable = transactionService.process_internal_transaction(
                sender_account=user,
                sender_password=payload.user_password,
                receiver_account=receiver,
                amount=amount,
                reference=reference,
                tnx_type=TransactionType.SEND_MONEY
            )
            

            return GlobalResponse(
                success=True,
                message="Sent money successfully",
                data={
                    "transaction_id": transaction.transaction_id,
                    "amount": transaction.amount,
                    "service_charge": transaction.service_charge,
                    "total_deducted": transaction.amount+transaction.service_charge,
                    "status": "completed"
                }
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

    
