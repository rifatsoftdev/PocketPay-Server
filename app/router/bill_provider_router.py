from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from app.core.db.database import get_db
from app.schema import (
    BillProviderProfileCreateRequest,
    BillProviderProfileUpdateRequest,
    GlobalResponse,
)
from app.services.account.billproviderprofile_service import BillProviderProfileService


bill_provider_router = APIRouter()


# ==============================================================================

@bill_provider_router.post(
    "/profile",
    response_model=GlobalResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_bill_provider_profile(
    payload: BillProviderProfileCreateRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    return BillProviderProfileService(db=db, request=request).create_profile(payload)


# ==============================================================================

@bill_provider_router.get("/profile", response_model=GlobalResponse)
def get_bill_provider_profile(
    request: Request,
    db: Session = Depends(get_db),
):
    return BillProviderProfileService(db=db, request=request).get_profile()


# ==============================================================================

@bill_provider_router.patch("/profile", response_model=GlobalResponse)
def update_bill_provider_profile(
    payload: BillProviderProfileUpdateRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    return BillProviderProfileService(db=db, request=request).update_profile(payload)


# ==============================================================================
