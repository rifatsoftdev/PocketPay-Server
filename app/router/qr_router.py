import io
import json

import qrcode
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import StreamingResponse
from pydantic import EmailStr
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.constants.colors import AnsiColor
from app.core.db.database import get_db
from app.models import AccountTable


qr_router = APIRouter()


@qr_router.get("/generate-qr")
async def generate_qr_api(
    request: Request,
    db: Session = Depends(get_db),
    email_address: EmailStr = Query(...),
):
    """Generate the authenticated user's personal payment QR from their email."""
    try:
        user_agent: str = request.headers.get("User-Agent")
        device_uuid: str = request.headers.get("X-Device-UUID")
        device_name: str = request.headers.get("X-Device-Name")
        device_type: str = request.headers.get("X-Device-Type")
        platform: str = request.headers.get("X-Platform")
        user: AccountTable = request.state.user

        authenticated_user: AccountTable | None = getattr(request.state, "user", None)

        if not authenticated_user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication required",
            )

        target_user = db.query(AccountTable).filter(
            func.lower(AccountTable.email_address) == str(email_address).lower()
        ).first()

        if not target_user:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
        
        if target_user.account_id != authenticated_user.account_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only generate your own personal QR",
            )

        qr_data = {
            "qr_type": "self",
            "email_address": target_user.email_address,
        }
        qr = qrcode.QRCode(
            version=None,
            error_correction=qrcode.constants.ERROR_CORRECT_H,
            box_size=10,
            border=4,
        )
        qr.add_data(json.dumps(qr_data, separators=(",", ":")))
        qr.make(fit=True)

        image = qr.make_image(fill_color="black", back_color="white")
        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        buffer.seek(0)

        return StreamingResponse(
            buffer,
            media_type="image/png",
            headers={"Content-Disposition": "inline; filename=personal-qr.png"},
        )
    
    except HTTPException:
        raise

    except Exception as exc:
        print(f"{AnsiColor.RED}INFO{AnsiColor.RESET}: QR generation failed: {exc}")
        raise HTTPException(status_code=500, detail="QR generation failed")

    
