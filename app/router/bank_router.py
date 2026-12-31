from fastapi import APIRouter, BackgroundTasks, Depends, Request
from sqlalchemy.orm import Session

from app.core.db.database import get_db
from app.schema import (
    BankCreateRequest,
    BankStatusRequest,
    BankTransactionReviewRequest,
    BankUpdateRequest,
    BankToPocketRequest,
    PocketToBankRequest,
)
from app.services.bank.bank_service import BankServises, BankServisesAdmin


bank_router = APIRouter()
admin_bank_router = APIRouter()



# ==============================================================================
# Bank Management User API
# ==============================================================================

@bank_router.get("/banks")
def get_banks(db: Session = Depends(get_db)):
    return BankServises(db=db, background_tasks=None, request=None).get_banks()


@bank_router.post("/pocket2bank")
def pocket_to_bank(
    payload: PocketToBankRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    return BankServises(
        db=db,
        background_tasks=background_tasks,
        request=request,
    ).pocket_to_bank(payload=payload)


@bank_router.post("/bank2pocket")
def bank_to_pocket(
    payload: BankToPocketRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    return BankServises(
        db=db,
        background_tasks=background_tasks,
        request=request,
    ).bank_to_pocket(payload=payload)




# ==============================================================================
# Bank Management Admin API
# ==============================================================================

@admin_bank_router.get("")
def admin_list_banks(
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    return BankServisesAdmin(
        db=db,
        background_tasks=background_tasks,
        request=request,
    ).get_all_banks()


@admin_bank_router.get("/{bank_id}")
def admin_get_bank(
    bank_id: str,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    return BankServisesAdmin(
        db=db,
        background_tasks=background_tasks,
        request=request,
    ).get_bank(bank_id)


@admin_bank_router.post("")
def admin_create_bank(
    payload: BankCreateRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    return BankServisesAdmin(
        db=db,
        background_tasks=background_tasks,
        request=request,
    ).add_new_bank(payload)


@admin_bank_router.patch("/{bank_id}")
def admin_update_bank(
    bank_id: str,
    payload: BankUpdateRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    return BankServisesAdmin(
        db=db,
        background_tasks=background_tasks,
        request=request,
    ).update_bank(bank_id, payload)


@admin_bank_router.patch("/{bank_id}/status")
def admin_set_bank_status(
    bank_id: str,
    payload: BankStatusRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    return BankServisesAdmin(
        db=db,
        background_tasks=background_tasks,
        request=request,
    ).set_bank_status(bank_id, payload)


@admin_bank_router.get("/transactions/pending")
def admin_list_pending_bank_transactions(
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    return BankServisesAdmin(
        db=db,
        background_tasks=background_tasks,
        request=request,
    ).get_pending_bank_transactions()


@admin_bank_router.patch("/transactions/{transaction_id}/review")
def admin_review_bank_transaction(
    transaction_id: str,
    payload: BankTransactionReviewRequest,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    return BankServisesAdmin(
        db=db,
        background_tasks=background_tasks,
        request=request,
    ).review_bank_transaction(transaction_id, payload)




# ==============================================================================
# ==============================================================================
