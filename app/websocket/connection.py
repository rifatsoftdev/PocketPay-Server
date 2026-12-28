# PocketPay-Server/app/websocket/connection.py

from dataclasses import dataclass, field
from datetime import datetime, timezone
from fastapi import WebSocket
from typing import Any



@dataclass
class Connection:
    account_id: str
    user_type: str
    websocket: WebSocket

    connected_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    device_uuid: str | None = None

    async def send(self, message: dict[str, Any]) -> bool:
        try:
            await self.websocket.send_json(message)
            return True
        
        except Exception:
            return False

    async def close(self, code: int = 1000):
        try:
            await self.websocket.close(code=code)
        except Exception:
            pass


