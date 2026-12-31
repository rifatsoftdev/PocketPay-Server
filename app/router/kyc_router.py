from fastapi import APIRouter, Depends, Request, Query, BackgroundTasks, UploadFile, File
from sqlalchemy.orm import Session
from datetime import datetime, timezone
from typing import Optional

from app.core.db.database import get_db
from app.schema import GlobalResponse, KYCUpdateRequest, AdminNotifyRequest

from admin.schema.admin_schema import *
from app.schema import *

from app.services.admin.access_services import AdminAccessServices



kyc_router = APIRouter()
kyc_router_admin = APIRouter()


# ==============================================================================
# KYC Management User API
# ==============================================================================




# ==============================================================================
# KYC Management Admin API
# ==============================================================================

@kyc_router_admin.get("/list-kyc-request", response_model=GlobalResponse)
async def list_kyc_request(
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    adminAccessServices = AdminAccessServices(
        db=db,
        background_tasks=background_tasks,
        request=request,
    )

    return adminAccessServices.list_kyc_request()


@kyc_router_admin.get("/kyc-request-details/{user_id}", response_model=GlobalResponse)
async def kyc_request_details(
    user_id: str,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    adminAccessServices = AdminAccessServices(
        db=db,
        background_tasks=background_tasks,
        request=request,
    )

    return adminAccessServices.kyc_request_details()


@kyc_router_admin.post("/update-kyc-request", response_model=GlobalResponse)
async def update_kyc_request(
    payload: KYCUpdateRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    adminAccessServices = AdminAccessServices(
        db=db,
        background_tasks=background_tasks,
        request=request,
    )

    return adminAccessServices.update_kyc_request(payload=payload)



# ==============================================================================
# ==============================================================================