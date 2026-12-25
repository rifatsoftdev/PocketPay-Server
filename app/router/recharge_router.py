from fastapi import APIRouter, Depends, BackgroundTasks, Request
from sqlalchemy.orm import Session

from app.core.db.database import get_db

from app.schema.recharge_schemas import MobileRechargeRequest, NewOperatorRequest, OperatorDeactivateRequest, OperatorActivateRequest
from app.services import RechargeServices



recharge_router = APIRouter()




# ==============================================================================

@recharge_router.get("/operators")
async def get_operators(
    request: Request,
    background_tasks: BackgroundTasks,
    country_code: str | None = None,
    db: Session = Depends(get_db)
):
    """Get all mobile operators."""
    rechargeServices = RechargeServices(
        db=db,
        background_tasks=background_tasks,
        request=request,
    )

    return rechargeServices.get_operators(country_code=country_code)




# ==============================================================================

@recharge_router.post("/recharge")
async def mobile_recharge(
    payload: MobileRechargeRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """Pay bill endpoint."""
    rechargeServices = RechargeServices(
        db=db,
        background_tasks=background_tasks,
        request=request,
    )

    return rechargeServices.mobile_recharge(payload=payload)




# ==============================================================================

@recharge_router.post("/new-operator")
async def add_new_operator(
    payload: NewOperatorRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """Add new mobile operator."""
    
    rechargeServices = RechargeServices(
        db=db,
        background_tasks=background_tasks,
        request=request,
    )

    return rechargeServices.add_new_operator(payload=payload)


@recharge_router.put("/operator-update")
async def update_operator(
    payload: NewOperatorRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    rechargeServices = RechargeServices(
        db=db,
        background_tasks=background_tasks,
        request=request,
    )
    return rechargeServices.update_operator(payload=payload)




# ==============================================================================

@recharge_router.post("/deactivate-operator")
async def deactivate_operator(
    payload: OperatorDeactivateRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    
    rechargeServices = RechargeServices(
        db=db,
        background_tasks=background_tasks,
        request=request,
    )

    return rechargeServices.deactivate_operator(payload=payload)




@recharge_router.post("/activate-operator")
async def activate_operator(
    payload: OperatorActivateRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    
    rechargeServices = RechargeServices(
        db=db,
        background_tasks=background_tasks,
        request=request,
    )

    return rechargeServices.activate_operator(payload=payload)




# ==============================================================================
# ==============================================================================
