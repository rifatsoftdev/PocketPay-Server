from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks, Request, Header
from sqlalchemy.orm import Session
from typing import List
from decimal import Decimal

from app.constants.string import String
from app.constants.colors import AnsiColor
from app.constants.env import ENV

from app.core.database import get_db

from app.enums.transactions_enum import TransactionType, TransactionStatus, TransactionDirection
from app.enums.notification_enum import NotificationType

from app.enums import PaymentMethods, ActivityStatus

from app.models.bank_table import BankTable
from app.models.wallet_table import WalletTable
from app.models.transaction_table import TransactionTable

from app.schema.bank_schema import BankListOut, PocketToBankRequest, BankToPocketRequest
from app.schema.global_schema import GlobalResponse

from app.services.auth.user_verification import UserVerificationService
from app.utils.generators import Generators
from app.services.notification.noticication_services import NotificationServices, NotificationData
from app.utils import TimezoneHelpers

from app.services import BankServises




bank_router = APIRouter()





# ==============================================================================

@bank_router.get("/banks")
async def get_banks(
    request: Request,
    background_tasks: BackgroundTasks,
    authorization: str = Header(None),
    db: Session = Depends(get_db)
):
    bankServises = BankServises(
        db=db,
        background_tasks=background_tasks,
        request=request,
        authorization=authorization
    )

    return bankServises.get_banks()




# ==============================================================================

@bank_router.post("/pocket2bank")
async def pocket_to_bank(
    payload: PocketToBankRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    authorization: str = Header(None),
    db: Session = Depends(get_db)
):
    """Transfer money from pocket wallet to bank account."""
    bankServises = BankServises(
        db=db,
        background_tasks=background_tasks,
        request=request,
        authorization=authorization
    )

    return bankServises.pocket_to_bank(payload=payload)




# ==============================================================================

@bank_router.post("/bank2pocket")
async def bank_to_pocket(
    payload: BankToPocketRequest,
    background_tasks: BackgroundTasks,
    request: Request,
    authorization: str = Header(None),
    db: Session = Depends(get_db)
):
    """Transfer money from bank account to pocket wallet."""
    bankServises = BankServises(
        db=db,
        background_tasks=background_tasks,
        request=request,
        authorization=authorization
    )

    return bankServises.bank_to_pocket(payload=payload)




# ==============================================================================
# ==============================================================================
