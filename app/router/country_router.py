from fastapi import APIRouter, Depends, BackgroundTasks, Request
from sqlalchemy.orm import Session

from app.core.db.database import get_db
from app.core.rate_limit.policy import DEFAULT_LIMIT
from app.dependencies.rate_limit import rate_limit
from app.schema import NewCountryRequest, DisableCountryRequest
from app.services import CountryService, CountryServiceAdmin



country_router = APIRouter()
country_router_admin = APIRouter()


# ==============================================================================
# Country Management User API
# ==============================================================================

@country_router.get("/counties", dependencies=[Depends(rate_limit(DEFAULT_LIMIT))])
async def get_counties(
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    countryService = CountryService(
        db=db,
        background_tasks=background_tasks,
        request=request,
    )

    return countryService.get_active_countries()




# ==============================================================================
# Country Management Admin API
# ==============================================================================

@country_router.post("/add-new-country")
async def new_country(
    request: Request,
    payload: NewCountryRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    countryService = CountryServiceAdmin(
        db=db,
        background_tasks=background_tasks,
        request=request,
    )

    return countryService.add_new_country(payload=payload)


@country_router.put("/country-edit/{country_id}")
async def edit_country(
    country_id: str,
    request: Request,
    payload: NewCountryRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    countryService = CountryServiceAdmin(
        db=db,
        background_tasks=background_tasks,
        request=request,
    )

    return countryService.edit_country(country_id=country_id, payload=payload)


@country_router.post("/inactive-country")
async def inactive_country(
    request: Request,
    payload: DisableCountryRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    countryService = CountryServiceAdmin(
        db=db,
        background_tasks=background_tasks,
        request=request,
    )

    return countryService.inactive_country(payload=payload)


@country_router.post("/active-country")
async def active_country(
    request: Request,
    payload: DisableCountryRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    countryService = CountryServiceAdmin(
        db=db,
        background_tasks=background_tasks,
        request=request,
    )

    return countryService.active_country(payload=payload)




# ==============================================================================
# ==============================================================================
