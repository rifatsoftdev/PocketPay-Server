from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.db.database import get_db
from app.enums import ActivityStatus
from app.models import CountryTable
from app.schema import GlobalResponse
from app.services.admin.admin_verification import AdminVerificationService
from app.utils import Generators



admin_country_router = APIRouter()


class CountryPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")
    country_name: str = Field(min_length=1, max_length=100)
    country_code: str = Field(min_length=1, max_length=4)
    country_iso: str = Field(min_length=2, max_length=3)
    flag_emoji: str = Field(min_length=1, max_length=16)
    currency: str = Field(min_length=1, max_length=10)
    currency_symbol: str = Field(min_length=1, max_length=10)


class CountryStatusPayload(BaseModel):
    is_active: bool


def _authorize(request: Request, db: Session):
    return AdminVerificationService(db=db, request=request).verify_authorization()


def _serialize(country: CountryTable) -> dict:
    return {
        "country_id": country.country_id,
        "country_name": country.country_name,
        "country_code": country.country_code,
        "country_iso": country.country_iso,
        "flag_emoji": country.flag_emoji,
        "currency": country.currency,
        "currency_symbol": country.currency_symbol,
        "status": country.status.value,
    }




# ==============================================================================

@admin_country_router.get("")
def list_countries(request: Request, db: Session = Depends(get_db)):
    _authorize(request, db)
    countries = db.query(CountryTable).order_by(CountryTable.country_name).all()
    return GlobalResponse(success=True, message="Countries fetched", data={"countries": [_serialize(c) for c in countries]})




# ==============================================================================

@admin_country_router.post("")
def create_country(payload: CountryPayload, request: Request, db: Session = Depends(get_db)):
    _authorize(request, db)
    values = {key: value.strip() for key, value in payload.model_dump().items()}
    country = CountryTable(country_id=Generators.generate_id("country"), **values, status=ActivityStatus.ACTIVE)
    try:
        db.add(country)
        db.commit()
        db.refresh(country)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Country name, code, or ISO already exists")
    return GlobalResponse(success=True, message="Country added", data={"country": _serialize(country)})




# ==============================================================================

@admin_country_router.put("/{country_id}")
def update_country(country_id: str, payload: CountryPayload, request: Request, db: Session = Depends(get_db)):
    _authorize(request, db)
    country = db.query(CountryTable).filter(CountryTable.country_id == country_id).first()
    if not country:
        raise HTTPException(status_code=404, detail="Country not found")
    for key, value in payload.model_dump().items():
        setattr(country, key, value.strip())
    try:
        db.commit()
        db.refresh(country)
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Country name, code, or ISO already exists")
    return GlobalResponse(success=True, message="Country updated", data={"country": _serialize(country)})




# ==============================================================================

@admin_country_router.patch("/{country_id}/status")
def set_country_status(country_id: str, payload: CountryStatusPayload, request: Request, db: Session = Depends(get_db)):
    _authorize(request, db)
    country = db.query(CountryTable).filter(CountryTable.country_id == country_id).first()
    if not country:
        raise HTTPException(status_code=404, detail="Country not found")
    country.status = ActivityStatus.ACTIVE if payload.is_active else ActivityStatus.INACTIVE
    db.commit()
    return GlobalResponse(success=True, message="Country status updated", data={"country": _serialize(country)})




# ==============================================================================

@admin_country_router.delete("/{country_id}")
def delete_country(country_id: str, request: Request, db: Session = Depends(get_db)):
    _authorize(request, db)
    country = db.query(CountryTable).filter(CountryTable.country_id == country_id).first()
    if not country:
        raise HTTPException(status_code=404, detail="Country not found")
    if country.users or country.operators:
        raise HTTPException(status_code=409, detail="Country is linked to users or mobile operators and cannot be deleted")
    db.delete(country)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Country is in use and cannot be deleted")
    return GlobalResponse(success=True, message="Country deleted", data={})






# ==============================================================================
# ==============================================================================
