from typing import Optional
from fastapi import BackgroundTasks, HTTPException, Request, status
from sqlalchemy.orm import Session
from decimal import Decimal

from app.core.logger import app_logger
from app.constants import AnsiColor, String
from app.enums import ActivityStatus, BillCategory, NotificationType, TransactionType
from app.models import BillProviderProfileTable, TransactionTable, AccountTable
from app.schema import (
    PayBillRequest, BillTransactionDetailsRequest, 
    BillProviderCreateRequest, GlobalResponse
)
from app.services.transaction.transaction_service import TransactionService
from app.services.notification.notification_services import NotificationServices, NotificationData, NotificationEvent
from app.services.auth.user_verification import UserVerificationService



class BillServices:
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
    def _provider_response(provider: BillProviderProfileTable) -> dict:
        metadata = provider.meta_data or {}
        return {
            "category": provider.category,
            "company_id": provider.account_id,
            "company_logo": provider.company_logo,
            "company_name": provider.company_name,
            "description": provider.description,
            "is_gateway": bool(metadata.get("is_gateway", False)),
            "min_amount": metadata.get("min_amount"),
            "max_amount": metadata.get("max_amount"),
            "status": provider.status.value,
            "created_at": provider.created_at,
            "updated_at": provider.updated_at,
        }

    def get_bill_providers(
        self,
        category: Optional[str] = None,
        status: Optional[str] = None,
        search: Optional[str] = None,
        page: int = 1,
        limit: int = 50
    ) -> GlobalResponse:
        try:
            query = self.db.query(BillProviderProfileTable)

            if status:
                try:
                    status_enum = ActivityStatus(status.lower())
                    query = query.filter(BillProviderProfileTable.status == status_enum)
                except ValueError:
                    raise HTTPException(status_code=400, detail="Invalid status")
            else:
                query = query.filter(
                    BillProviderProfileTable.status == ActivityStatus.ACTIVE
                )

            if category:
                try:
                    category_enum = BillCategory(category.lower())
                    query = query.filter(BillProviderProfileTable.category == category_enum)
                except ValueError:
                    raise HTTPException(status_code=400, detail="Invalid bill category")

            if search:
                query = query.filter(BillProviderProfileTable.company_name.ilike(f"%{search}%"))

            total = query.count()
            offset = (page - 1) * limit
            providers = query.order_by(BillProviderProfileTable.company_name).offset(offset).limit(limit).all()

            # if not providers:
            #     raise HTTPException(status_code=404, detail="Bill categories not found")

            providers_out = [self._provider_response(p) for p in providers]

            return GlobalResponse(
                success=True,
                message="Bill categories fetched successfully",
                data={"bill_categories": providers_out},
                pagination={
                    "page": page,
                    "limit": limit,
                    "total": total,
                    "total_pages": (total + limit - 1) // limit
                }
            )
        except HTTPException:
            raise

        except Exception as e:
            app_logger.error(e)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=String.SERVER_ERROR
            )

    def get_bill_categories(self, category: str) -> GlobalResponse:
        try:
            try:
                category_enum = BillCategory(category.lower())
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid bill category")

            bill_categories = self.db.query(BillProviderProfileTable).filter(
                BillProviderProfileTable.category == category_enum,
                BillProviderProfileTable.status == ActivityStatus.ACTIVE
            ).all()

            if not bill_categories:
                raise HTTPException(status_code=404, detail="Bill categories not found")

            providers_out = [self._provider_response(p) for p in bill_categories]

            return GlobalResponse(
                success=True,
                message="Bill categories fetched successfully",
                data={"bill_categories": providers_out}
            )
        
        except HTTPException:
            raise

        except Exception as e:
            app_logger.error(e)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=String.SERVER_ERROR
            )
    
    def bill_transaction_details(self, payload: BillTransactionDetailsRequest) -> GlobalResponse:
        try:
            user: AccountTable = UserVerificationService(
                db=self.db, request=self.request
            ).verify_authorization()

            tx = self.db.query(TransactionTable).filter(
                TransactionTable.transaction_id == payload.transaction_id,
                TransactionTable.sender_account_id == user.account_id,
                TransactionTable.transaction_type == TransactionType.BILL_PAYMENT
            ).first()

            if not tx:
                raise HTTPException(status_code=404, detail="Transaction not found")

            metadata = tx.meta_data or {}

            return GlobalResponse(
                success=True, message="Transaction fetched successfully",
                data={
                    "transaction_id": tx.transaction_id,
                    "company_id": metadata.get("provider_id"),
                    "company_name": metadata.get("provider_name"),
                    "service_charge": float(tx.service_charge or 0),
                    "total_deducted": float((tx.amount or 0) + (tx.service_charge or 0)),
                    "currency": tx.currency, "status": str(tx.status),
                    "amount": float(tx.amount), "reference": tx.reference,
                    "created_at": tx.created_at,
                }
            )
        except HTTPException:
            raise

        except Exception as e:
            app_logger.error(e)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=String.SERVER_ERROR
            )

    def pay_bill(
        self,
        payload: PayBillRequest
    ) -> GlobalResponse:
        try:
            user_agent: str = self.request.headers.get("User-Agent")
            device_uuid: str = self.request.headers.get("X-Device-UUID")
            device_name: str = self.request.headers.get("X-Device-Name")
            device_type: str = self.request.headers.get("X-Device-Type")
            platform: str = self.request.headers.get("X-Platform")
            user: AccountTable = self.request.state.user

            amount = Decimal(str(payload.amount))
            reference = payload.reference if payload.reference else "N/A"

            if amount <= 0:
                raise HTTPException(status_code=400, detail="Amount must be greater than zero")

            try:
                category = BillCategory(str(payload.category).lower())
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid bill category")

            provider = self.db.query(BillProviderProfileTable).filter(
                BillProviderProfileTable.account_id == payload.company_id,
                BillProviderProfileTable.category == category,
                BillProviderProfileTable.status == ActivityStatus.ACTIVE
            ).first()

            if not provider:
                raise HTTPException(status_code=404, detail="Bill provider not found")

            provider_data = provider.meta_data or {}
            minimum = provider_data.get("min_amount")
            maximum = provider_data.get("max_amount")

            if minimum is not None and amount < Decimal(str(minimum)):
                raise HTTPException(
                    status_code=400,
                    detail=f"Minimum bill amount is {minimum}"
                )
            if maximum is not None and amount > Decimal(str(maximum)):
                raise HTTPException(
                    status_code=400,
                    detail=f"Maximum bill amount is {maximum}"
                )

            transaction = TransactionService(
                db=self.db,
                background_tasks=self.background_tasks,
                request=self.request,
            ).process_external_transaction(
                sender_account=user,
                sender_password=payload.user_password,
                amount=amount,
                tnx_type=TransactionType.BILL_PAYMENT,
                receiver_account=payload.bill_account,
                reference=reference,
                account_id=provider.account_id,
                account_name=provider.company_name,
                meta_data={
                    "bill_category": category.value,
                    "provider_logo": provider.company_logo,
                },
            )
            transaction_id = transaction.transaction_id
            service_charge = transaction.service_charge or Decimal("0")
            total = amount + service_charge

            return GlobalResponse(
                success=True,
                message="Bill paid successfully",
                data={
                    "transaction_id": transaction_id,
                    "amount": float(amount),
                    "service_charge": float(service_charge),
                    "total_deducted": float(total),
                    "status": transaction.status.value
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

    def add_bill_provider(self, request: BillProviderCreateRequest) -> GlobalResponse:
        try:
            user = UserVerificationService(db=self.db, request=self.request).verify_authorization(
                advance_check=True,
                user_password=request.user_password,
            )

            try:
                category = BillCategory(request.category)
            except ValueError:
                raise HTTPException(status_code=400, detail="Invalid bill category")

            existing = self.db.query(BillProviderProfileTable).filter(
                BillProviderProfileTable.company_name == request.company_name
            ).first()
            if existing:
                raise HTTPException(status_code=400, detail="Company name already exists")
            if self.db.query(BillProviderProfileTable).filter(
                BillProviderProfileTable.account_id == user.account_id
            ).first():
                raise HTTPException(status_code=400, detail="A bill provider profile already exists for this account")

            if request.min_amount is not None and request.max_amount is not None:
                if request.min_amount > request.max_amount:
                    raise HTTPException(status_code=400, detail="min_amount cannot be greater than max_amount")

            new_provider = BillProviderProfileTable(
                account_id=user.account_id,
                category=category,
                company_logo=request.company_logo,
                company_name=request.company_name,
                description=request.description,
                meta_data={
                    "company_api": request.company_api,
                    "company_user_id": request.company_user_id,
                    "min_amount": request.min_amount,
                    "max_amount": request.max_amount,
                },
            )
            self.db.add(new_provider)
            self.db.flush()

            try:
                notificationServices = NotificationServices(
                    db=self.db,
                    background_tasks=self.background_tasks
                )

                notificationServices.send_notification(
                    NotificationData(
                        user_id=user.account_id,
                        title="Bill Provider Request Received",
                        body=f"You have requested to become a bill provider. The request was successful. Wait for provider ID {new_provider.account_id} to be activated.",
                        noty_type=NotificationType.REQUEST,
                    )
                )

            except Exception as e:
                app_logger.error(e)

            self.db.commit()
            self.db.refresh(new_provider)

            return GlobalResponse(
                success=True,
                message="Bill provider added successfully",
                data={}
            )

        except HTTPException: raise
        except Exception as e:
            self.db.rollback()
            app_logger.error(e)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=String.SERVER_ERROR
            )

