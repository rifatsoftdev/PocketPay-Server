from decimal import Decimal

from fastapi import BackgroundTasks, HTTPException, Request
from sqlalchemy.orm import Session

from app.constants import AnsiColor, String
from app.enums import ActivityStatus, NotificationType, TransactionType
from app.models import AccountTable, AdminTable, DonationTable, TransactionTable
from app.schema import (
    DonationOrgRemoveRequest,
    DonationOrgRequest,
    DonationResponse,
    DonationsRequest,
    GlobalResponse,
)
from app.services.auth.token_service import TokenGenerators
from app.services.admin.admin_verification import AdminVerificationService
from app.services.auth.user_verification import UserVerificationService
from app.services.transaction.transaction_service import TransactionService


class DonationServices(TokenGenerators):
    def __init__(self, db: Session, background_tasks: BackgroundTasks, request: Request):
        super().__init__()
        self.db = db
        self.background_tasks = background_tasks
        self.request = request

    def _verify_admin_request(self) -> AdminTable:
        return AdminVerificationService(
            db=self.db,
            background_tasks=self.background_tasks,
            request=self.request,
        ).verify_authorization()

    def get_donations(self) -> GlobalResponse:
        try:
            donations = self.db.query(DonationTable).filter(
                DonationTable.status == ActivityStatus.ACTIVE
            ).order_by(DonationTable.organization_name).all()
            return GlobalResponse(
                success=True,
                message="Donations fetched successfully",
                data={"donations": [DonationResponse.model_validate(item) for item in donations]},
            )
        except Exception as exc:
            print(f"{AnsiColor.RED}INFO{AnsiColor.RESET}:     {exc}")
            raise HTTPException(status_code=500, detail=String.SERVER_ERROR)

    def make_donation(self, payload: DonationsRequest) -> GlobalResponse:
        try:
            user: AccountTable = UserVerificationService(
                db=self.db, request=self.request
            ).verify_authorization(
                advance_check=True,
                user_password=payload.user_password,
            )
            amount = Decimal(str(payload.amount))
            if amount <= 0:
                raise HTTPException(status_code=400, detail="Amount must be greater than zero")

            organization = self.db.query(DonationTable).filter(
                DonationTable.organization_id == payload.organization_id,
                DonationTable.status == ActivityStatus.ACTIVE,
            ).first()
            if not organization:
                raise HTTPException(status_code=404, detail="Organization not found")
            if organization.min_amount is not None and amount < organization.min_amount:
                raise HTTPException(status_code=400, detail=f"Minimum donation amount is {organization.min_amount}")
            if organization.max_amount is not None and amount > organization.max_amount:
                raise HTTPException(status_code=400, detail=f"Maximum donation amount is {organization.max_amount}")

            transaction = TransactionService(
                db=self.db,
                background_tasks=self.background_tasks,
                request=self.request,
            ).process_external_transaction(
                sender_account=user,
                amount=amount,
                tnx_type=TransactionType.DONATION,
                receiver_account=str(organization.organization_id),
                reference=payload.reference,
                account_id=str(organization.organization_id),
                account_name=organization.organization_name,
                meta_data={
                    "organization_logo": organization.organization_logo,
                    "donation_api": organization.organization_api,
                },
            )

            return GlobalResponse(
                success=True,
                message="Donation successful",
                data={
                    "transaction_id": transaction.transaction_id,
                    "amount": amount,
                    "service_charge": transaction.service_charge or Decimal("0"),
                    "status": transaction.status.value,
                },
            )
        except HTTPException:
            self.db.rollback()
            raise
        except Exception as exc:
            self.db.rollback()
            print(f"{AnsiColor.RED}INFO{AnsiColor.RESET}:     {exc}")
            raise HTTPException(status_code=500, detail=String.SERVER_ERROR)

    def organization_request(self, payload: DonationOrgRequest) -> GlobalResponse:
        try:
            self._verify_admin_request()
            if payload.min_amount is not None and payload.min_amount < 0:
                raise HTTPException(status_code=400, detail="min_amount cannot be negative")
            if payload.max_amount is not None and payload.max_amount < 0:
                raise HTTPException(status_code=400, detail="max_amount cannot be negative")
            if (payload.min_amount is not None and payload.max_amount is not None
                    and payload.min_amount > payload.max_amount):
                raise HTTPException(status_code=400, detail="min_amount cannot be greater than max_amount")

            organization = DonationTable(
                organization_name=payload.organization_name,
                description=payload.description,
                organization_logo=payload.organization_logo,
                organization_api=payload.organization_api,
                min_amount=payload.min_amount,
                max_amount=payload.max_amount,
                meta_data=payload.meta_data,
                status=ActivityStatus.ACTIVE,
            )
            self.db.add(organization)
            self.db.commit()
            self.db.refresh(organization)
            return GlobalResponse(
                success=True,
                message="Donation organization added successfully",
                data={"organization_id": organization.organization_id, "status": organization.status.value},
            )
        except HTTPException:
            self.db.rollback()
            raise
        except Exception as exc:
            self.db.rollback()
            print(f"{AnsiColor.RED}INFO{AnsiColor.RESET}:     {exc}")
            raise HTTPException(status_code=500, detail=String.SERVER_ERROR)

    def organization_remove_request(self, payload: DonationOrgRemoveRequest) -> GlobalResponse:
        try:
            self._verify_admin_request()
            organization = self.db.query(DonationTable).filter(
                DonationTable.organization_id == payload.organization_id
            ).first()
            if not organization:
                raise HTTPException(status_code=404, detail="Organization not found")
            organization.status = ActivityStatus.INACTIVE
            self.db.commit()
            return GlobalResponse(success=True, message="Organization removed successfully", data={})
        except HTTPException:
            self.db.rollback()
            raise
        except Exception as exc:
            self.db.rollback()
            print(f"{AnsiColor.RED}INFO{AnsiColor.RESET}:     {exc}")
            raise HTTPException(status_code=500, detail=String.SERVER_ERROR)

    def edit_organization(self, organization_id: int, payload: DonationOrgRequest) -> GlobalResponse:
        try:
            self._verify_admin_request()
            organization = self.db.query(DonationTable).filter(
                DonationTable.organization_id == organization_id
            ).first()
            if not organization:
                raise HTTPException(status_code=404, detail="Organization not found")
            if payload.min_amount is not None and payload.min_amount < 0:
                raise HTTPException(status_code=400, detail="min_amount cannot be negative")
            if payload.max_amount is not None and payload.max_amount < 0:
                raise HTTPException(status_code=400, detail="max_amount cannot be negative")
            if (payload.min_amount is not None and payload.max_amount is not None
                    and payload.min_amount > payload.max_amount):
                raise HTTPException(status_code=400, detail="min_amount cannot be greater than max_amount")

            organization.organization_name = payload.organization_name
            organization.description = payload.description
            organization.organization_logo = payload.organization_logo
            organization.organization_api = payload.organization_api
            organization.min_amount = payload.min_amount
            organization.max_amount = payload.max_amount
            organization.meta_data = payload.meta_data
            self.db.commit()
            return GlobalResponse(
                success=True,
                message="Donation organization updated successfully",
                data={"organization_id": organization.organization_id},
            )
        except HTTPException:
            self.db.rollback()
            raise
        except Exception as exc:
            self.db.rollback()
            print(f"{AnsiColor.RED}INFO{AnsiColor.RESET}:     {exc}")
            raise HTTPException(status_code=500, detail=String.SERVER_ERROR)
