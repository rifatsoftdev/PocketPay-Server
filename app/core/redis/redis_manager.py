# PocketPay-Server/app/core/redis/redis_manager.py

import json

from typing import Any, Optional

from app.core.redis.config import redis_client



class RedisManager:
    def __init__(self):
        self.redis = redis_client

    # Insert / Update
    async def set(
        self,
        key: str,
        value: Any,
        expire: Optional[int] = None
    ) -> bool:

        if isinstance(value, (dict, list)):
            value = json.dumps(value)

        return await self.redis.set(
            key,
            value,
            ex=expire
        )

    # Get
    async def get(self, key: str) -> Any:

        value = await self.redis.get(key)

        if value is None:
            return None

        # Values written as dicts/lists are JSON. Keep scalar strings such as
        # numeric OTPs as strings instead of decoding "123456" to integer 123456.
        if isinstance(value, str) and value[:1] in ("{", "["):
            try:
                return json.loads(value)
            except json.JSONDecodeError:
                pass

        return value

    # Delete
    async def delete(self, key: str) -> int:
        return await self.redis.delete(key)

    # Execute an atomic Redis Lua script.
    async def eval(self, script: str, numkeys: int, *keys_and_args: Any) -> Any:
        return await self.redis.eval(script, numkeys, *keys_and_args)

    # Check existence
    async def exists(self, key: str) -> bool:
        return bool(self.redis.exists(key))

    # Set expiry
    async def expire(self, key: str, seconds: int) -> bool:
        return self.redis.expire(key, seconds)

    # Get remaining TTL
    async def ttl(self, key: str) -> int:
        return await self.redis.ttl(key)

    # Hash insert / update
    async def hset(self, key: str, data: dict) -> int:
        serialized = {
            field: json.dumps(value) if isinstance(value, (dict, list)) else value
            for field, value in data.items()
        }
        return await self.redis.hset(key, mapping=serialized)

    # Hash get
    async def hgetall(self, key: str) -> dict:
        return await self.redis.hgetall(key)

    # Hash update single field
    async def hupdate(
        self,
        key: str,
        field: str,
        value: Any
    ) -> int:
        return await self.redis.hset(key, field, value)

    # Hash get single field
    async def hget(self, key: str, field: str) -> Optional[str]:
        return await self.redis.hget(key, field)

    # Ping
    async def ping(self) -> bool:
        return bool(await self.redis.ping())


redis_manager = RedisManager()
