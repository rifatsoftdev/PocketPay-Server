from fastapi import APIRouter, BackgroundTasks, Depends, Query, Request
from sqlalchemy.orm import Session

from app.core.db.database import get_db
from app.schema import *
from app.services.education.education_service import EducationService, EducationServiceAdmin



education_router = APIRouter()
education_router_admin = APIRouter()



# ==============================================================================
# Education Fee Management User API
# ==============================================================================

@education_router.get("/institutes")
def list_education_institutes(
    search: str | None = None,
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    return EducationService(
        db=db
    ).list_institutes(search=search, page=page, limit=limit)


@education_router.post("/pay")
def pay_education_fee(
    payload: EducationFeePaymentRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    return EducationService(
        db=db,
        request=request,
        background_tasks=background_tasks
    ).pay_fee(payload)




# ==============================================================================
# Education Fee Management Admin API
# ==============================================================================

@education_router_admin.get("/institutes")
def admin_list_education_institutes(
    request: Request,
    search: str | None = None,
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    return EducationService(db=db).list_institutes(
        search=search,
        page=page,
        limit=limit,
        include_inactive=True
    )


@education_router_admin.post("/institutes")
def create_education_institute(
    payload: EducationInstituteCreateRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    return EducationService(
        db=db,
        request=request
    ).create_institute(payload)


@education_router_admin.patch("/institutes/{institute_id}")
def update_education_institute(
    institute_id: int,
    payload: EducationInstituteUpdateRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    return EducationService(
        db=db,
        request=request
    ).update_institute(institute_id, payload)


@education_router_admin.patch("/institutes/{institute_id}/status")
def set_education_institute_status(
    institute_id: int,
    payload: EducationInstituteStatusRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    return EducationService(
        db=db, 
        request=request
    ).set_institute_status(institute_id, payload)





# ==============================================================================
# ==============================================================================
