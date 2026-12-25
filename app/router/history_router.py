from fastapi import APIRouter, Depends, BackgroundTasks, Request
from sqlalchemy.orm import Session

from app.core.db.database import get_db

from app.services import HistoryServices, SessionServices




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

@history_router.get("/all-notifications")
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

@history_router.get("/all-session")
async def all_notifications(
    background_tasks: BackgroundTasks,
    request: Request,
    db: Session = Depends(get_db),
):
    sessionServices = SessionServices(
        db=db,
        background_tasks=background_tasks,
        request=request,
    )
    
    return sessionServices.all_session()





# ==============================================================================
# ==============================================================================
