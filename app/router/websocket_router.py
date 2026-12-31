
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.websocket.manager import manager
from app.websocket.dependencies import (
    authenticate_websocket,
    authenticate_admin,
)
from app.websocket.events import WebSocketEvent



websocket_router = APIRouter()


async def websocket_connection(
    websocket: WebSocket,
    user: dict,
):

    connection = await manager.connect(
        websocket=websocket,
        account_id=user["account_id"],
        user_type=user["user_type"],
        device_uuid=user.get("device_uuid"),
    )

    try:
        await connection.send({
            "event": WebSocketEvent.CONNECTED.value,
            "data": {
                "message": "WebSocket connected successfully",
            },
        })

        while True:

            message = await websocket.receive_json()

            event = message.get("event")

            if event == WebSocketEvent.PING.value:
                await connection.send({
                    "event": WebSocketEvent.PONG.value,
                    "data": {},
                })

            # Client cannot send notification events.
            # Server controls notification dispatching.

    except WebSocketDisconnect:
        pass

    except Exception:
        pass

    finally:
        await manager.disconnect(
            account_id=user["account_id"],
            websocket=websocket,
            user_type=user["user_type"],
        )




# ==============================================================================

@websocket_router.websocket("/user")
async def user_websocket(
    websocket: WebSocket,
):

    try:
        user = await authenticate_websocket(websocket)

        if user["user_type"] == "ADMIN":
            await websocket.close(code=1008)
            return

        await websocket_connection(websocket, user)

    except Exception:
        await websocket.close(code=1008)




# ==============================================================================

@websocket_router.websocket("/admin")
async def admin_websocket(
    websocket: WebSocket,
):

    try:
        admin = await authenticate_admin(websocket)

        await websocket_connection(websocket, admin)

    except Exception:
        await websocket.close(code=1008)




# ==============================================================================
# ==============================================================================
