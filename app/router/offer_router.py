from fastapi import APIRouter, BackgroundTasks, Depends, Query, Request
from sqlalchemy.orm import Session

from app.core.db.database import get_db
from app.schema import OfferCreateRequest, OfferUpdateRequest
from app.services import OfferServices


offer_router = APIRouter()
offer_router_admin = APIRouter()



# ==============================================================================
# Offer Management User API
# ==============================================================================

@offer_router.get("/offers")
async def get_offers(
    background_tasks: BackgroundTasks,
    request: Request,
    include_expired: bool = Query(False),
    db: Session = Depends(get_db),
):
    offerServices = OfferServices(
        db=db,
        background_tasks=background_tasks,
        request=request,
    )

    return offerServices.list_offers(include_expired=include_expired)


@offer_router.get("/offers/{offer_id}")
async def get_offer(
    offer_id: int,
    background_tasks: BackgroundTasks,
    request: Request,
    db: Session = Depends(get_db),
):
    offerServices = OfferServices(
        db=db,
        background_tasks=background_tasks,
        request=request,
    )

    return offerServices.get_offer(offer_id=offer_id)





# ==============================================================================
# Offer Management Admin API
# ==============================================================================

@offer_router_admin.post("/add-offer")
async def add_offer(
    payload: OfferCreateRequest,
    background_tasks: BackgroundTasks,
    request: Request,
    db: Session = Depends(get_db),
):
    offerServices = OfferServices(
        db=db,
        background_tasks=background_tasks,
        request=request,
    )

    return offerServices.create_offer(payload=payload)


@offer_router_admin.put("/edit-offer")
async def edit_offer(
    payload: OfferUpdateRequest,
    background_tasks: BackgroundTasks,
    request: Request,
    db: Session = Depends(get_db),
):
    offerServices = OfferServices(
        db=db,
        background_tasks=background_tasks,
        request=request,
    )

    return offerServices.update_offer(payload=payload)


@offer_router_admin.delete("/delete-offer/{offer_id}")
async def delete_offer(
    offer_id: int,
    background_tasks: BackgroundTasks,
    request: Request,
    db: Session = Depends(get_db),
):
    offerServices = OfferServices(
        db=db,
        background_tasks=background_tasks,
        request=request,
    )

    return offerServices.delete_offer(offer_id=offer_id)




# ==============================================================================
# ==============================================================================
