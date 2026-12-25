from fastapi import APIRouter, BackgroundTasks, Depends, Query, Request
from sqlalchemy.orm import Session

from app.core.db.database import get_db
from app.schema import EducationFeePaymentRequest
from app.services.education.education_service import EducationService


education_router = APIRouter()


@education_router.get("/institutes")
def list_education_institutes(
    search: str | None = None,
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    return EducationService(db=db).list_institutes(search=search, page=page, limit=limit)


@education_router.post("/pay")
def pay_education_fee(
    payload: EducationFeePaymentRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    return EducationService(db=db, request=request, background_tasks=background_tasks).pay_fee(payload)
