from typing import Any

from fastapi import APIRouter, Body, Depends, Request
from sqlalchemy.orm import Session

from admin.enums import AdminRole
from app.core.db.database import get_db
from app.enums import FeeCalculationType, FeePayer
from app.models import AdminTable
from app.schema import GlobalResponse
from app.services.admin.admin_verification import AdminVerificationService
from app.services.admin.transaction_fee_services import TransactionFeeServices


transaction_fee_router = APIRouter()


@transaction_fee_router.get("/list", response_model=GlobalResponse)
async def list_transaction_fees(
    request: Request,
    db: Session = Depends(get_db),
):
    result = TransactionFeeServices(db).get_fees()
    admin: AdminTable = request.state.admin
    result.data["can_edit"] = AdminRole(admin.role) == AdminRole.SUPER_ADMIN
    result.data["calculation_types"] = [item.value for item in FeeCalculationType]
    result.data["fee_payers"] = [item.value for item in FeePayer]
    return result


@transaction_fee_router.put(
    "/{fee_id}",
    response_model=GlobalResponse,
    dependencies=[Depends(AdminVerificationService().require_super_admin())],
)
async def update_transaction_fee(
    fee_id: str,
    payload: dict[str, Any] = Body(...),
    db: Session = Depends(get_db),
):
    return TransactionFeeServices(db).update_fee(fee_id, payload)
