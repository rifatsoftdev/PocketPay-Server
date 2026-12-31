import io
import json

from fastapi import APIRouter, Depends, HTTPException, Request, Query, status
from fastapi.responses import StreamingResponse
from fastapi.concurrency import run_in_threadpool
from sqlalchemy.orm import Session
from decimal import Decimal
from typing import Optional

from app.core.db.database import get_db
from app.core.logger import app_logger
from app.models import (
    AccountTable, AgentProfileTable,
    BillProviderProfileTable, MerchantProfileTable,
    UserProfileTable,
)
from app.schema.qr_schema import (
    AgentQRRequest, BillerQRRequest,
    MerchantQRRequest, TypedQRRequest,
)
from app.services.qr.qr_card import render_qr_card



qr_router = APIRouter()



# ==============================================================================

@qr_router.post("/generate-qr/typed")
async def generate_typed_qr_api(
    payload: TypedQRRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    """Create an operational QR image without changing the legacy personal QR API."""
    request_user: AccountTable = request.state.user
    user = db.query(AccountTable).filter(
        AccountTable.account_id == request_user.account_id
    ).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")

    if isinstance(payload, AgentQRRequest):
        profile = db.query(AgentProfileTable).filter(
            AgentProfileTable.account_id == user.account_id
        ).first()
        if not profile or profile.agent_id != payload.agent_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Agent QR must match your agent profile")
    elif isinstance(payload, MerchantQRRequest):
        profile = db.query(MerchantProfileTable).filter(
            MerchantProfileTable.account_id == user.account_id
        ).first()
        if not profile or profile.merchant_id != payload.merchant_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Merchant QR must match your merchant profile")
    elif isinstance(payload, BillerQRRequest):
        profile = db.query(BillProviderProfileTable).filter(
            BillProviderProfileTable.account_id == user.account_id
        ).first()
        if not profile or profile.biller_id != payload.biller_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Biller QR must match your biller profile")

    user_profile: UserProfileTable = user.user_profile
    qr_payload = payload.model_dump(mode="json", exclude_none=True)
    if getattr(payload, "amount", None) is not None:
        # Keep monetary values numeric in the QR JSON payload.
        qr_payload["amount"] = float(payload.amount)
    qr_data = json.dumps(qr_payload, separators=(",", ":"))

    png = await run_in_threadpool(
        render_qr_card,
        user_profile.full_name if user_profile else "PocketPay user",
        user.email_address,
        qr_data,
        user_profile.profile_image_url if user_profile else None,
        getattr(payload, "amount", None),
    )
    return StreamingResponse(
        io.BytesIO(png),
        media_type="image/png",
        headers={
            "Content-Disposition": f"inline; filename=pocketpay-{payload.type}-qr.png",
            "Cache-Control": "no-store",
        },
    )




# ==============================================================================

@qr_router.get("/generate-qr")
async def generate_qr_api(
    request: Request,
    amount: Optional[Decimal] = Query(None, gt=0, max_digits=12, decimal_places=2),
):
    try:
        user: AccountTable = request.state.user
        user_profile: UserProfileTable = user.user_profile

        qr_data = {
            "qr_type": "personal",
            "version": 1,
            "email_address": user.email_address,
            "account_number": user.account_number,
            "amount": str(amount) if amount is not None else None,
        }

        png = await run_in_threadpool(
            render_qr_card,
            user_profile.full_name,
            user.email_address,
            json.dumps(qr_data, separators=(",", ":")),
            user_profile.profile_image_url,
            amount,
        )

        return StreamingResponse(
            io.BytesIO(png),
            media_type="image/png",
            headers={
                "Content-Disposition": "inline; filename=pocketpay-personal-qr.png",
                "Cache-Control": "no-store",
            },
        )

    except HTTPException:
        raise

    except Exception as exc:
        app_logger.exception(f"QR generation failed: {exc}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="QR generation failed",
        )
