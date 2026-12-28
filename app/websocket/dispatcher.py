# PocketPay-Server/app/websocket/dispatcher.py

from typing import Any

from app.websocket.manager import manager



class WebSocketDispatcher:

    @staticmethod
    def create_message(
        event: str,
        data: dict[str, Any],
    ) -> dict[str, Any]:

        return {
            "event": event,
            "data": data,
        }

    async def send_to_user(
        self,
        account_id: str,
        event: str,
        data: dict[str, Any],
    ) -> int:

        message = self.create_message(event, data)

        return await manager.send_to_user(
            account_id,
            message,
        )

    async def send_to_admins(
        self,
        event: str,
        data: dict[str, Any],
    ) -> int:

        message = self.create_message(event, data)

        return await manager.broadcast_admins(message)

    async def send_to_admin(
        self,
        account_id: str,
        event: str,
        data: dict[str, Any],
    ) -> int:

        message = self.create_message(event, data)

        return await manager.send_to_admin(
            account_id,
            message,
        )

    async def broadcast_users(
        self,
        event: str,
        data: dict[str, Any],
    ) -> int:

        message = self.create_message(event, data)

        return await manager.broadcast_users(message)

    async def broadcast(
        self,
        event: str,
        data: dict[str, Any],
    ) -> int:

        message = self.create_message(event, data)

        return await manager.broadcast(message)


dispatcher = WebSocketDispatcher()
