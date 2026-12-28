from fastapi import APIRouter, Depends, BackgroundTasks, Request
from sqlalchemy.orm import Session

from app.constants import String, AnsiColor, ENV

from app.core.db.database import get_db

from app.schema.bank_schema import BankListOutResponse, PocketToBankRequest, BankToPocketRequest
from app.services.notification.notification_services import NotificationServices, NotificationData, NotificationEvent
from app.services import BankServises




bank_router = APIRouter()





# ==============================================================================

@bank_router.get("/banks")
async def get_banks(
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    bankServises = BankServises(
        db=db,
        background_tasks=background_tasks,
        request=request,
    )

    return bankServises.get_banks()




# ==============================================================================

@bank_router.post("/pocket2bank")
async def pocket_to_bank(
    payload: PocketToBankRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """Transfer money from pocket wallet to bank account."""
    bankServises = BankServises(
        db=db,
        background_tasks=background_tasks,
        request=request,
    )

    return bankServises.pocket_to_bank(payload=payload)




# ==============================================================================

@bank_router.post("/bank2pocket")
async def bank_to_pocket(
    payload: BankToPocketRequest,
    background_tasks: BackgroundTasks,
    request: Request,
    db: Session = Depends(get_db)
):
    """Transfer money from bank account to pocket wallet."""
    bankServises = BankServises(
        db=db,
        background_tasks=background_tasks,
        request=request,
    )

    return bankServises.bank_to_pocket(payload=payload)




# ==============================================================================
# ==============================================================================
