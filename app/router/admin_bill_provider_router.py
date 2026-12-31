from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.db.database import get_db
from app.enums import ActivityStatus
from app.models import BillProviderProfileTable
from app.schema import GlobalResponse
from app.services.admin.admin_verification import AdminVerificationService



admin_bill_provider_router = APIRouter()


class BillProviderStatusPayload(BaseModel):
    status: ActivityStatus


def _authorize(request: Request, db: Session):
    return AdminVerificationService(db=db, request=request).verify_authorization()


def _serialize(provider: BillProviderProfileTable) -> dict:
    metadata = provider.meta_data or {}
    return {
        "company_id": provider.account_id,
        "company_name": provider.company_name,
        "description": provider.description,
        "category": provider.category.value,
        "company_logo": provider.company_logo,
        "status": provider.status.value,
        "min_amount": metadata.get("min_amount"),
        "max_amount": metadata.get("max_amount"),
        "created_at": provider.created_at,
    }




# ==============================================================================

@admin_bill_provider_router.get("")
def list_bill_provider_requests(request: Request, db: Session = Depends(get_db)):
    _authorize(request, db)

    providers = (
        db.query(BillProviderProfileTable)
        .order_by(BillProviderProfileTable.created_at.desc())
        .all()
    )
    
    return GlobalResponse(
        success=True,
        message="Bill provider requests fetched",
        data={"bill_providers": [_serialize(provider) for provider in providers]},
    )




# ==============================================================================

@admin_bill_provider_router.patch("/{account_id}/status")
def update_bill_provider_status(
    account_id: str,
    payload: BillProviderStatusPayload,
    request: Request,
    db: Session = Depends(get_db),
):
    _authorize(request, db)
    provider = (
        db.query(BillProviderProfileTable)
        .filter(BillProviderProfileTable.account_id == account_id)
        .first()
    )
    if not provider:
        raise HTTPException(status_code=404, detail="Bill provider request not found")

    provider.status = payload.status
    db.commit()
    db.refresh(provider)

    return GlobalResponse(
        success=True,
        message="Bill provider status updated",
        data={"bill_provider": _serialize(provider)},
    )
