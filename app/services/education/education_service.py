from decimal import Decimal

from fastapi import BackgroundTasks, HTTPException, Request
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.logger import app_logger
from app.enums import ActivityStatus, TransactionType
from app.models import AccountTable, EducationInstituteTable
from app.schema import (
    EducationFeePaymentRequest,
    EducationInstituteCreateRequest,
    EducationInstituteStatusRequest,
    EducationInstituteUpdateRequest,
    GlobalResponse,
)
from app.services.admin.admin_verification import AdminVerificationService
from app.services.auth.user_verification import UserVerificationService
from app.services.transaction.transaction_service import TransactionService



class EducationService:
    def __init__(self, db: Session, request: Request = None, background_tasks: BackgroundTasks = None):
        self.db = db
        self.request = request
        self.background_tasks = background_tasks

    @staticmethod
    def _serialize(institute: EducationInstituteTable) -> dict:
        return {
            "institute_id": institute.institute_id,
            "institute_code": institute.institute_code,
            "institute_name": institute.institute_name,
            "institute_type": institute.institute_type,
            "logo_url": institute.logo_url,
            "description": institute.description,
            "min_amount": str(institute.min_amount) if institute.min_amount is not None else None,
            "max_amount": str(institute.max_amount) if institute.max_amount is not None else None,
            "meta_data": institute.meta_data or {},
            "status": institute.status.value,
            "created_at": institute.created_at,
            "updated_at": institute.updated_at,
        }

    def list_institutes(self, search: str | None = None, page: int = 1, limit: int = 50, include_inactive: bool = False) -> GlobalResponse:
        query = self.db.query(EducationInstituteTable)
        if not include_inactive:
            query = query.filter(EducationInstituteTable.status == ActivityStatus.ACTIVE)
            
        if search:
            term = f"%{search.strip()}%"
            query = query.filter(
                EducationInstituteTable.institute_name.ilike(term)
                | EducationInstituteTable.institute_code.ilike(term)
            )
        total = query.count()
        institutes = query.order_by(EducationInstituteTable.institute_name).offset((page - 1) * limit).limit(limit).all()
        app_logger.debug("Education institute list retrieved: page=%s limit=%s total=%s", page, limit, total)
        return GlobalResponse(
            success=True,
            message="Education institutes fetched successfully",
            data={"institutes": [self._serialize(item) for item in institutes]},
            pagination={"page": page, "limit": limit, "total": total, "total_pages": (total + limit - 1) // limit},
        )

    def create_institute(self, payload: EducationInstituteCreateRequest) -> GlobalResponse:
        self._verify_admin()
        institute = EducationInstituteTable(**payload.model_dump(), status=ActivityStatus.ACTIVE)
        try:
            self.db.add(institute)
            self.db.commit()
            self.db.refresh(institute)
            app_logger.info("Education institute created: institute_id=%s", institute.institute_id)
            return GlobalResponse(success=True, message="Education institute created", data={"institute": self._serialize(institute)})
        except IntegrityError:
            self.db.rollback()
            app_logger.warning("Education institute creation conflict: institute_code=%s", payload.institute_code)
            raise HTTPException(status_code=409, detail="Institute code already exists")
        except Exception:
            self.db.rollback()
            app_logger.exception("Education institute creation failed")
            raise

    def update_institute(self, institute_id: int, payload: EducationInstituteUpdateRequest) -> GlobalResponse:
        self._verify_admin()
        institute = self._get_institute(institute_id)
        updates = payload.model_dump(exclude_unset=True)
        for field, value in updates.items():
            setattr(institute, field, value)
        minimum = institute.min_amount
        maximum = institute.max_amount
        if minimum is not None and maximum is not None and minimum > maximum:
            raise HTTPException(status_code=400, detail="min_amount cannot be greater than max_amount")
        try:
            self.db.commit()
            self.db.refresh(institute)
            app_logger.info("Education institute updated: institute_id=%s", institute_id)
            return GlobalResponse(success=True, message="Education institute updated", data={"institute": self._serialize(institute)})
        except IntegrityError:
            self.db.rollback()
            app_logger.warning("Education institute update conflict: institute_id=%s", institute_id)
            raise HTTPException(status_code=409, detail="Institute code already exists")
        except Exception:
            self.db.rollback()
            app_logger.exception("Education institute update failed: institute_id=%s", institute_id)
            raise

    def set_institute_status(self, institute_id: int, payload: EducationInstituteStatusRequest) -> GlobalResponse:
        self._verify_admin()
        institute = self._get_institute(institute_id)
        institute.status = ActivityStatus.ACTIVE if payload.is_active else ActivityStatus.INACTIVE
        self.db.commit()
        self.db.refresh(institute)
        app_logger.info("Education institute status changed: institute_id=%s active=%s", institute_id, payload.is_active)
        return GlobalResponse(
            success=True,
            message="Education institute activated" if payload.is_active else "Education institute deactivated",
            data={"institute": self._serialize(institute)},
        )

    def pay_fee(self, payload: EducationFeePaymentRequest) -> GlobalResponse:
        user: AccountTable = UserVerificationService(db=self.db, request=self.request).verify_authorization(
            advance_check=True,
            user_password=payload.user_password,
        )
        institute = self.db.query(EducationInstituteTable).filter(
            EducationInstituteTable.institute_id == payload.institute_id,
            EducationInstituteTable.status == ActivityStatus.ACTIVE,
        ).first()
        if not institute:
            raise HTTPException(status_code=404, detail="Active education institute not found")

        amount = Decimal(str(payload.amount))
        if institute.min_amount is not None and amount < institute.min_amount:
            raise HTTPException(status_code=400, detail=f"Minimum payment amount is {institute.min_amount}")
        if institute.max_amount is not None and amount > institute.max_amount:
            raise HTTPException(status_code=400, detail=f"Maximum payment amount is {institute.max_amount}")

        try:
            transaction = TransactionService(
                db=self.db,
                background_tasks=self.background_tasks,
                request=self.request,
            ).process_external_transaction(
                sender_account=user,
                amount=amount,
                tnx_type=TransactionType.EDUCATION_FEE,
                receiver_account=payload.student_id,
                reference=payload.reference,
                account_id=str(institute.institute_id),
                account_name=institute.institute_name,
                meta_data={
                    "payment_category": "education_fee",
                    "institute_code": institute.institute_code,
                    "institute_type": institute.institute_type,
                    "student_id": payload.student_id,
                    "student_name": payload.student_name,
                    "fee_type": payload.fee_type,
                    "academic_session": payload.academic_session,
                },
            )
            app_logger.info("Education fee payment completed: transaction_id=%s institute_id=%s", transaction.transaction_id, institute.institute_id)
            return GlobalResponse(
                success=True,
                message="Education fee paid successfully",
                data={
                    "transaction_id": transaction.transaction_id,
                    "institute_id": institute.institute_id,
                    "institute_name": institute.institute_name,
                    "student_id": payload.student_id,
                    "amount": str(amount),
                    "service_charge": str(transaction.service_charge or Decimal("0")),
                    "total_deducted": str(amount + (transaction.service_charge or Decimal("0"))),
                    "status": transaction.status.value,
                },
            )
        except HTTPException:
            self.db.rollback()
            raise
        except Exception:
            self.db.rollback()
            app_logger.exception("Education fee payment failed: institute_id=%s", institute.institute_id)
            raise

    def _verify_admin(self):
        return AdminVerificationService(db=self.db, request=self.request).verify_authorization()

    def _get_institute(self, institute_id: int) -> EducationInstituteTable:
        institute = self.db.query(EducationInstituteTable).filter(
            EducationInstituteTable.institute_id == institute_id
        ).first()
        if not institute:
            raise HTTPException(status_code=404, detail="Education institute not found")

        return institute


class EducationServiceAdmin:
    def __init__(self, db: Session, request: Request = None, background_tasks: BackgroundTasks = None):
        self.db = db
        self.request = request
        self.background_tasks = background_tasks




