from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect, BackgroundTasks, Request, Header
from sqlalchemy.orm import Session

from app.constants import AnsiColor, String
from app.schema import PaymentRequest, GlobalResponse
from app.models import DevTable
from app.enums import TransactionType, TransactionStatus, TransactionDirection
from app.utils import Generators, utcnow
from app.services.auth.user_verification import UserVerificationService
from app.services.dev.developer_services import DeveloperServices

from app.core.database import get_db, SessionLocal




dev_router = APIRouter()



# ==============================================================================

@dev_router.post("/make-payment")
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




# ==============================================================================
@dev_router.websocket("/connect/{user_id}")
async def dev_connect(websocket: WebSocket, user_id: str):
    db = SessionLocal()
    try:
        developerServices = DeveloperServices(
            db=db,
            background_tasks=None, # WebSocket connection doesn't need BG tasks
            request=None,
            authorization=None
        )
        await developerServices.dev_connect(websocket=websocket, user_id=user_id)
    finally:
        db.close()




# ==============================================================================
@dev_router.post("/request-developer")
async def request_developer(
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    developerServices = DeveloperServices(
        db=db,
        background_tasks=background_tasks,
        request=request,
    )

    return developerServices.request_developer(payload=None)




# ==============================================================================
@dev_router.post("/cancel-developer")
async def cancel_developer(
    # payload: GlobalRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    developerServices = DeveloperServices(
        db=db,
        background_tasks=background_tasks,
        request=request,
    )

    return developerServices.cancel_developer(payload=None)







# ==============================================================================
# ==============================================================================
