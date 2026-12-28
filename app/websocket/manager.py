# PocketPay-Server/app/websocket/manager.py

from collections import defaultdict
from fastapi import WebSocket
from typing import Any

from app.websocket.connection import Connection



class ConnectionManager:

    def __init__(self):
        # account_id -> multiple connections
        self.user_connections: dict[str, dict[str, Connection]] = (
            defaultdict(dict)
        )

        self.admin_connections: dict[str, dict[str, Connection]] = (
            defaultdict(dict)
        )

    async def connect(
        self,
        websocket: WebSocket,
        account_id: str,
        user_type: str,
        device_uuid: str | None = None,
    ) -> Connection:

        await websocket.accept()

        connection = Connection(
            account_id=account_id,
            user_type=user_type,
            websocket=websocket,
            device_uuid=device_uuid,
        )

        connections = (
            self.admin_connections
            if user_type.upper() == "ADMIN"
            else self.user_connections
        )

        # Use device_uuid when available.
        # Otherwise use a unique connection key.
        import uuid

        connection_id = device_uuid or str(uuid.uuid4())

        connections[account_id][connection_id] = connection

        return connection

    async def disconnect(
        self,
        account_id: str,
        websocket: WebSocket,
        user_type: str,
    ):

        connections = (
            self.admin_connections
            if user_type.upper() == "ADMIN"
            else self.user_connections
        )

        account_connections = connections.get(account_id, {})

        for connection_id, connection in list(
            account_connections.items()
        ):
            if connection.websocket is websocket:
                account_connections.pop(connection_id)
                break

        if not account_connections:
            connections.pop(account_id, None)

    async def send_to_user(
        self,
        account_id: str,
        message: dict[str, Any],
    ) -> int:

        return await self._send(
            self.user_connections,
            account_id,
            message,
        )

    async def send_to_admin(
        self,
        account_id: str,
        message: dict[str, Any],
    ) -> int:

        return await self._send(
            self.admin_connections,
            account_id,
            message,
        )

    async def broadcast_users(
        self,
        message: dict[str, Any],
    ) -> int:

        return await self._broadcast(
            self.user_connections,
            message,
        )

    async def broadcast_admins(
        self,
        message: dict[str, Any],
    ) -> int:

        return await self._broadcast(
            self.admin_connections,
            message,
        )

    async def broadcast(
        self,
        message: dict[str, Any],
    ) -> int:

        user_count = await self.broadcast_users(message)
        admin_count = await self.broadcast_admins(message)

        return user_count + admin_count

    async def _send(
        self,
        connections: dict,
        account_id: str,
        message: dict[str, Any],
    ) -> int:

        account_connections = connections.get(account_id, {})
        sent = 0

        for connection_id, connection in list(
            account_connections.items()
        ):
            success = await connection.send(message)

            if success:
                sent += 1
            else:
                account_connections.pop(connection_id, None)

        if not account_connections:
            connections.pop(account_id, None)

        return sent

    async def _broadcast(
        self,
        connections: dict,
        message: dict[str, Any],
    ) -> int:

        sent = 0

        for account_id in list(connections.keys()):
            sent += await self._send(
                connections,
                account_id,
                message,
            )

        return sent

    def is_online(
        self,
        account_id: str,
        user_type: str = "USER",
    ) -> bool:

        connections = (
            self.admin_connections
            if user_type.upper() == "ADMIN"
            else self.user_connections
        )

        return bool(connections.get(account_id))

    def get_online_users(self) -> list[str]:
        return list(self.user_connections.keys())

    def get_online_admins(self) -> list[str]:
        return list(self.admin_connections.keys())

    def get_online_count(self) -> dict[str, int]:
        return {
            "users": len(self.user_connections),
            "admins": len(self.admin_connections),
        }

    async def disconnect_account(
        self,
        account_id: str,
        user_type: str = "USER",
    ) -> int:

        connections = (
            self.admin_connections
            if user_type.upper() == "ADMIN"
            else self.user_connections
        )

        account_connections = connections.pop(
            account_id, {}
        )

        for connection in account_connections.values():
            await connection.close(code=4001)

        return len(account_connections)


# Global manager instance
manager = ConnectionManager()
