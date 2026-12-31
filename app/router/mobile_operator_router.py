from fastapi import APIRouter, Depends, BackgroundTasks, Request, UploadFile, File
from sqlalchemy.orm import Session

from app.core.db.database import get_db
from app.schema.recharge_schemas import *
from app.services import RechargeServices, RechargeServicesAdmin



mobile_operator_router = APIRouter()
mobile_operator_router_admin = APIRouter()


# ==============================================================================
# Mobile Operator Management User API
# ==============================================================================

@mobile_operator_router.get("/operators")
async def get_operators(
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """Get all mobile operators."""
    rechargeServices = RechargeServices(
        db=db,
        background_tasks=background_tasks,
        request=request,
    )

    return rechargeServices.get_operators()


@mobile_operator_router.post("/recharge")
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
# Mobile Operator Management Admin API
# ==============================================================================

@mobile_operator_router_admin.get("/mobile-operator/operators")
async def get_operators(
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """Get all mobile operators."""
    rechargeServicesAdmin = RechargeServicesAdmin(
        db=db,
        background_tasks=background_tasks,
        request=request,
    )

    return rechargeServicesAdmin.get_operators()


@mobile_operator_router_admin.post("/mobile-operator/new-operator")
async def add_new_operator(
    payload: NewOperatorRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    logo: UploadFile = File(...)
):
    """Add new mobile operator."""
    
    rechargeServicesAdmin = RechargeServicesAdmin(
        db=db,
        background_tasks=background_tasks,
        request=request,
    )

    return rechargeServicesAdmin.add_new_operator(payload=payload)


@mobile_operator_router_admin.put("/mobile-operator/operator-update")
async def update_operator(
    payload: UpdateOperatorRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    rechargeServicesAdmin = RechargeServicesAdmin(
        db=db,
        background_tasks=background_tasks,
        request=request,
    )
    return rechargeServicesAdmin.update_operator(payload=payload)


@mobile_operator_router_admin.post("/mobile-operator/activate-operator")
async def activate_operator(
    payload: OperatorActivateRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    
    rechargeServicesAdmin = RechargeServicesAdmin(
        db=db,
        background_tasks=background_tasks,
        request=request,
    )

    return rechargeServicesAdmin.activate_operator(payload=payload)


@mobile_operator_router_admin.post("/mobile-operator/deactivate-operator")
async def deactivate_operator(
    payload: OperatorDeactivateRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    
    rechargeServices = RechargeServicesAdmin(
        db=db,
        background_tasks=background_tasks,
        request=request,
    )

    return rechargeServices.deactivate_operator(payload=payload)




# ==============================================================================
# ==============================================================================

