
from fastapi import WebSocket, WebSocketException, status


async def authenticate_websocket(
    websocket: WebSocket,
) -> dict:

    token = websocket.query_params.get("token")

    if not token:
        raise WebSocketException(
            code=status.WS_1008_POLICY_VIOLATION,
            reason="Authentication required",
        )

    try:
        payload = verify_access_token(token)

        if not payload:
            raise ValueError("Invalid token")

        account_id = payload.get("sub")
        user_type = payload.get("user_type")

        if not account_id or not user_type:
            raise ValueError("Invalid token payload")

        return {
            "account_id": str(account_id),
            "user_type": str(user_type).upper(),
            "device_uuid": payload.get("device_uuid"),
        }

    except Exception:
        raise WebSocketException(
            code=status.WS_1008_POLICY_VIOLATION,
            reason="Invalid or expired access token",
        )


async def authenticate_admin(
    websocket: WebSocket,
) -> dict:

    user = await authenticate_websocket(websocket)

    if user["user_type"] != "ADMIN":
        raise WebSocketException(
            code=status.WS_1008_POLICY_VIOLATION,
            reason="Admin access required",
        )

    return user
