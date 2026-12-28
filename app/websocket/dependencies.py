# PocketPay-Server/app/websocket/dependencies.py

from fastapi import WebSocket, WebSocketException, status

from app.core.db.database import SessionLocal
from app.models import AccountTable, AdminTable, SessionTable
from app.services.auth.token_service import TokenService



def _unauthorized(reason: str = "Invalid or expired access token") -> WebSocketException:
    return WebSocketException(
        code=status.WS_1008_POLICY_VIOLATION,
        reason=reason,
    )


def _get_access_token(websocket: WebSocket, cookie_name: str | None = None) -> str | None:
    authorization = websocket.headers.get("authorization", "")
    scheme, _, token = authorization.partition(" ")
    if scheme.lower() == "bearer" and token.strip():
        return token.strip()

    if cookie_name:
        token = websocket.cookies.get(cookie_name)
        if token:
            return token

    # Kept as a compatibility option for clients that cannot set headers/cookies.
    return websocket.query_params.get("token")


def _decode_access_token(token: str | None) -> dict:
    if not token:
        raise _unauthorized("Authentication required")

    payload = TokenService().decode_token(
        token,
        audience="pocketpay-api",
        issuer="pocketpay.dting.online",
    )
    if not payload or payload.get("type") != "access":
        raise _unauthorized()
    if not payload.get("sub") or not payload.get("sid"):
        raise _unauthorized("Invalid access token payload")
    return payload


async def authenticate_websocket(websocket: WebSocket) -> dict:
    payload = _decode_access_token(_get_access_token(websocket))
    db = SessionLocal()
    try:
        account = db.query(AccountTable).filter(
            AccountTable.account_id == payload["sub"]
        ).first()
        if not account:
            raise _unauthorized("User account not found")
        if account.settings and account.settings.account_locked:
            raise _unauthorized("Account is locked")

        session = db.query(SessionTable).filter(
            SessionTable.account_id == account.account_id,
            SessionTable.session_id == payload["sid"],
            SessionTable.is_login.is_(True),
        ).first()
        if not session:
            raise _unauthorized("Login session is no longer active")

        return {
            "account_id": account.account_id,
            "user_type": "USER",
            "device_uuid": session.device_uuid,
        }
    finally:
        db.close()


async def authenticate_admin(websocket: WebSocket) -> dict:
    payload = _decode_access_token(
        _get_access_token(websocket, cookie_name="admin_access_token")
    )
    db = SessionLocal()
    try:
        admin = db.query(AdminTable).filter(AdminTable.admin_id == payload["sub"]).first()
        if not admin or not admin.is_active:
            raise _unauthorized("Admin account is unavailable")

        session = db.query(SessionTable).filter(
            SessionTable.admin_id == admin.admin_id,
            SessionTable.session_id == payload["sid"],
            SessionTable.is_login.is_(True),
        ).first()
        if not session:
            raise _unauthorized("Admin login session is no longer active")

        return {
            "account_id": admin.admin_id,
            "user_type": "ADMIN",
            "device_uuid": session.device_uuid,
        }
    finally:
        db.close()
