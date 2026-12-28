from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.orm import Session

from app.core.db.database import get_db
from app.schema import (
    GlobalResponse,
    MerchantProfileCreateRequest,
    MerchantProfileUpdateRequest,
)
from app.services.account.merchantprofile_service import MerchantProfileService


merchant_router = APIRouter()


# ==============================================================================

@merchant_router.post(
    "/profile",
    response_model=GlobalResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_merchant_profile(
    payload: MerchantProfileCreateRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    return MerchantProfileService(db=db, request=request).create_profile(payload)


# ==============================================================================

@merchant_router.get("/profile", response_model=GlobalResponse)
def get_merchant_profile(
    request: Request,
    db: Session = Depends(get_db),
):
    return MerchantProfileService(db=db, request=request).get_profile()


# ==============================================================================

@merchant_router.patch("/profile", response_model=GlobalResponse)
def update_merchant_profile(
    payload: MerchantProfileUpdateRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    return MerchantProfileService(db=db, request=request).update_profile(payload)


# ==============================================================================
