from fastapi import APIRouter, Depends, BackgroundTasks, Request
from sqlalchemy.orm import Session

from app.core.db.database import get_db
from app.core.rate_limit.policy import DEFAULT_LIMIT
from app.dependencies.rate_limit import rate_limit

from app.services import HistoryServices
from app.schema import SendMoneyRequest

from app.services.wallet.wallet_service import WalletService





wallet_router = APIRouter()



# ==============================================================================

@wallet_router.get("/balance", dependencies=[Depends(rate_limit(DEFAULT_LIMIT))])
async def get_balance(
    background_tasks: BackgroundTasks,
    request: Request,
    db: Session = Depends(get_db),
):
    """Get user wallet balance."""
    walletService = WalletService(
        db=db,
        background_tasks=background_tasks,
        request=request
    )

    return walletService.get_balance()




# ==============================================================================

@wallet_router.post("/sent-money")
async def send_money(
    payload: SendMoneyRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """Send money to another user."""
    wallet_service = WalletService(
        db=db,
        background_tasks=background_tasks,
        request=request
    )

    return wallet_service.send_money(payload=payload)




# ==============================================================================

@wallet_router.get("/transaction-details/{transaction_id}")
async def transaction_details(
    transaction_id: str,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    historyServices = HistoryServices(
        db=db,
        background_tasks=background_tasks,
        request=request
    )

    return historyServices.transaction_details(transaction_id=transaction_id)




# ==============================================================================
# ==============================================================================
