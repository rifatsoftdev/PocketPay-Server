from fastapi import APIRouter, Depends, BackgroundTasks, Request, Header
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.constants import AnsiColor, String

from app.services.auth.user_verification import UserVerificationService
from app.services import HistoryServices
from app.utils import Helpers

from app.schema.global_schema import GlobalResponse



history_router = APIRouter()




# ==============================================================================

@history_router.get("/all-transactions")
async def all_transactions(
    background_tasks: BackgroundTasks,
    request: Request,
    db: Session = Depends(get_db),
):
    historyServices = HistoryServices(
        db=db,
        background_tasks=background_tasks,
        request=request
    )

    return historyServices.all_transactions()




# ==============================================================================

@history_router.post("/all-notifications")
async def all_notifications(
    background_tasks: BackgroundTasks,
    request: Request,
    db: Session = Depends(get_db),
):
    historyServices = HistoryServices(
        db=db,
        background_tasks=background_tasks,
        request=request,
    )
    
    return historyServices.all_notifications()






# ==============================================================================
# ==============================================================================
