from fastapi import APIRouter, Depends, BackgroundTasks, Query, Request
from sqlalchemy.orm import Session
from typing import List, Optional

from app.core.db.database import get_db
from app.schema import (
    BillProviderCreateRequest,
    PayBillRequest,
    BillHistoryRequest,
    BillTransactionDetailsRequest
)
from app.services.wallet.bill_services import BillServices



bill_router = APIRouter()


# ==============================================================================
# Bill Providers User API
# ==============================================================================

@bill_router.get("/providers")
async def get_bill_providers(
    category: Optional[str] = None,
    status: Optional[str] = None,
    search: Optional[str] = None,
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db)
):
    bill_service = BillServices(
        db=db,
        background_tasks=None,
        request=None,
    )
    
    return bill_service.get_bill_providers(
        category=category,
        status=status,
        search=search,
        page=page,
        limit=limit
    )


@bill_router.get("/providers/{category}")
async def get_bill_categories(
    category: str, 
    db: Session = Depends(get_db)
):
    bill_service = BillServices(
        db=db,
        background_tasks=None,
        request=None
    )
    return bill_service.get_bill_categories(category=category)


@bill_router.post("/pay-bill")
async def pay_bill(
    request: PayBillRequest,
    request_info: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    bill_service = BillServices(
        db=db,
        background_tasks=background_tasks,
        request=request_info,
    )
    
    return bill_service.pay_bill(request=request)




# ==============================================================================
# Bill Providers Admin API
# ==============================================================================

@bill_router.post("/new-provider")
async def add_bill_provider(
    request: BillProviderCreateRequest, 
    request_info: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    bill_service = BillServices(
        db=db, 
        background_tasks=background_tasks, 
        request=request_info,
    )

    return bill_service.add_bill_provider(request=request)




# ==============================================================================
# ==============================================================================
