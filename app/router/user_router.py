from fastapi import APIRouter, Depends, UploadFile, File, Request, Form, BackgroundTasks
from sqlalchemy.orm import Session
from typing import Optional
from datetime import date

from app.core.db.database import get_db
from app.core.rate_limit.policy import DEFAULT_LIMIT
from app.dependencies.rate_limit import rate_limit
from app.schema import GlobalResponse, SettingsUserUpdateRequest
from app.services import UserServices, HistoryServices, SessionServices



user_router = APIRouter()



ALLOWED_TYPES = ["image/jpeg", "image/jpg", "image/png", "image/webp"]
MAX_SIZE = 5 * 1024 * 1024  # 5MB


# ==============================================================================

@user_router.get("/profile", response_model=GlobalResponse, dependencies=[Depends(rate_limit(DEFAULT_LIMIT))])
async def get_profile(
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    return UserServices(
        db=db,
        background_tasks=background_tasks,
        request=request,
    ).get_profile()


# ==============================================================================

@user_router.post("/profile/update", dependencies=[Depends(rate_limit(DEFAULT_LIMIT))])
async def update_profile(
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),

    full_name: Optional[str] = Form(None),
    gender: Optional[str] = Form(None),
    date_of_birth: Optional[date] = Form(None),
    address: Optional[str] = Form(None),
    profile_picture: Optional[UploadFile] = File(None)
):
    return UserServices(
        db=db,
        background_tasks=background_tasks,
        request=request,
    ).update_profile(
        full_name=full_name,
        profile_picture=profile_picture,
        gender=gender,
        date_of_birth=date_of_birth,
        address=address
    )


# ==============================================================================

@user_router.patch("/settings", response_model=GlobalResponse, dependencies=[Depends(rate_limit(DEFAULT_LIMIT))])
async def update_user_settings(
    payload: SettingsUserUpdateRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    return UserServices(
        db=db,
        background_tasks=background_tasks,
        request=request,
    ).update_settings(payload)
    

# ==============================================================================

@user_router.post("/kyc/submit")
async def totp_enable(
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),

    date_of_birth: str = Form(...),
    user_gender: str = Form(...),
    document_number: str = Form(...),
    document_type: str = Form(...),
    front_image: UploadFile = File(...),
    back_image: UploadFile = File(...),
    user_face_image: UploadFile = File(...)
):
    return UserServices(
        db=db,
        background_tasks=background_tasks,
        request=request,
    ).kyc_submit(
        document_type=document_type,
        date_of_birth=date_of_birth,
        user_gender=user_gender,
        document_number=document_number,
        front_image=front_image,
        back_image=back_image,
        user_face_image=user_face_image
    )


# ==============================================================================

@user_router.get("/all-transactions")
async def all_transactions(
    background_tasks: BackgroundTasks,
    request: Request,
    db: Session = Depends(get_db),
):
    historyServices = HistoryServices(
        db=db,
        background_tasks=background_tasks,
        request=request
    )

    return historyServices.all_transactions()


# ==============================================================================

@user_router.get("/all-notifications")
async def all_notifications(
    background_tasks: BackgroundTasks,
    request: Request,
    db: Session = Depends(get_db),
):
    historyServices = HistoryServices(
        db=db,
        background_tasks=background_tasks,
        request=request,
    )
    
    return historyServices.all_notifications()


# ==============================================================================

@user_router.get("/all-session")
async def all_notifications(
    background_tasks: BackgroundTasks,
    request: Request,
    db: Session = Depends(get_db),
):
    sessionServices = SessionServices(
        db=db,
        background_tasks=background_tasks,
        request=request,
    )
    
    return sessionServices.all_session()



# ==============================================================================
# ==============================================================================
