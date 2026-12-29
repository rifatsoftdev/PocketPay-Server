from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.core.db.database import get_db
from app.schema import (
    EducationInstituteCreateRequest,
    EducationInstituteStatusRequest,
    EducationInstituteUpdateRequest,
)
from app.services.education.education_service import EducationService



admin_education_router = APIRouter()



# ==============================================================================

@admin_education_router.get("/institutes")
def admin_list_education_institutes(
    request: Request,
    search: str | None = None,
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    return EducationService(db=db, request=request).list_institutes(
        search=search, page=page, limit=limit, include_inactive=True
    )




# ==============================================================================

@admin_education_router.post("/institutes")
def create_education_institute(
    payload: EducationInstituteCreateRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    return EducationService(db=db, request=request).create_institute(payload)




# ==============================================================================

@admin_education_router.patch("/institutes/{institute_id}")
def update_education_institute(
    institute_id: int,
    payload: EducationInstituteUpdateRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    return EducationService(db=db, request=request).update_institute(institute_id, payload)




# ==============================================================================

@admin_education_router.patch("/institutes/{institute_id}/status")
def set_education_institute_status(
    institute_id: int,
    payload: EducationInstituteStatusRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    return EducationService(db=db, request=request).set_institute_status(institute_id, payload)




