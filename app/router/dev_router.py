from fastapi import APIRouter, Depends, WebSocket, BackgroundTasks, Request, Query
from sqlalchemy.orm import Session
from typing import Optional

from app.core.db.database import get_db, SessionLocal

from app.core.rate_limit.policy import DEFAULT_LIMIT
from app.dependencies.rate_limit import rate_limit
from app.schema import PaymentRequest, GlobalResponse, DeveloperReviewRequest
from app.schema.dev_schema import DeveloperRequest, DeveloperPasswordConfirm, DeveloperAppUpdate
from app.enums import TransactionType, TransactionStatus, TransactionDirection
from app.services.dev.developer_services import DeveloperServices





dev_router = APIRouter()
dev_router_admin = APIRouter()


# ==============================================================================
# Developer Management User API
# ==============================================================================

@dev_router.post("/make-payment", dependencies=[Depends(rate_limit(DEFAULT_LIMIT))])
def auto_payment(
    payload: PaymentRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    developerServices = DeveloperServices(
        db=db,
        background_tasks=background_tasks,
        request=request,
    )

    return developerServices.auto_payment(payload=payload)


@dev_router.websocket("/connect/{user_id}")
async def dev_connect(websocket: WebSocket, user_id: str):
    db = SessionLocal()
    try:
        developerServices = DeveloperServices(
            db=db,
            background_tasks=None, # WebSocket connection doesn't need BG tasks
            request=None,
        )
        await developerServices.dev_connect(websocket=websocket, user_id=user_id)
    finally:
        db.close()


@dev_router.post("/request-developer", dependencies=[Depends(rate_limit(DEFAULT_LIMIT))])
async def request_developer(
    payload: DeveloperRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    developerServices = DeveloperServices(
        db=db,
        background_tasks=background_tasks,
        request=request,
    )

    return developerServices.request_developer(payload)


@dev_router.get("/apps", response_model=GlobalResponse, dependencies=[Depends(rate_limit(DEFAULT_LIMIT))])
async def list_developer_apps(
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    developerServices = DeveloperServices(
        db=db,
        background_tasks=background_tasks,
        request=request,
    )

    return developerServices.list_developer_apps()


@dev_router.post("/apps/{dev_id}/credentials", response_model=GlobalResponse, dependencies=[Depends(rate_limit(DEFAULT_LIMIT))])
async def reveal_developer_credentials(
    dev_id: str,
    payload: DeveloperPasswordConfirm,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    return DeveloperServices(
        db=db,
        background_tasks=background_tasks,
        request=request
    ).reveal_credentials(dev_id, payload)


@dev_router.patch("/apps/{dev_id}", response_model=GlobalResponse, dependencies=[Depends(rate_limit(DEFAULT_LIMIT))])
async def update_developer_app(
    dev_id: str,
    payload: DeveloperAppUpdate,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    return DeveloperServices(
        db=db, 
        background_tasks=background_tasks,
        request=request
    ).update_developer_app(dev_id, payload)


@dev_router.patch("/apps/{dev_id}/disable", response_model=GlobalResponse, dependencies=[Depends(rate_limit(DEFAULT_LIMIT))])
async def disable_developer_app(
    dev_id: str,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    return DeveloperServices(
        db=db,
        background_tasks=background_tasks,
        request=request
    ).disable_developer(dev_id)


@dev_router.delete("/apps/{dev_id}", response_model=GlobalResponse, dependencies=[Depends(rate_limit(DEFAULT_LIMIT))])
async def remove_developer_app(
    dev_id: str,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    return DeveloperServices(
        db=db,
        background_tasks=background_tasks,
        request=request
    ).remove_developer(dev_id)




# ==============================================================================
# Demeloper Management Admin API
# ==============================================================================

@dev_router_admin.get("/developer-requests", response_model=GlobalResponse)
async def list_developer_requests(
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    request_status: Optional[str] = Query(None, pattern="^(pending|approved|rejected|revoked)$"),
):
    return DeveloperServices(db=db, background_tasks=background_tasks, request=request).admin_list_developer_requests(request_status)


@dev_router_admin.patch("/developer-requests/{dev_id}", response_model=GlobalResponse)
async def edit_developer_request(
    dev_id: str,
    payload: DeveloperAppUpdate,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    return DeveloperServices(db=db, background_tasks=background_tasks, request=request).admin_update_developer(dev_id, payload)


@dev_router_admin.post("/developer-requests/{dev_id}/review", response_model=GlobalResponse)
async def review_developer_request(
    dev_id: str,
    payload: DeveloperReviewRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    return DeveloperServices(db=db, background_tasks=background_tasks, request=request).admin_review_developer(dev_id, payload)





# ==============================================================================
# ==============================================================================
