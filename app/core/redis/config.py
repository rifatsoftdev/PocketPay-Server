# PocketPay-Server/app/core/config.py

import redis.asyncio as redis

from app.constants import ENV


redis_client = redis.from_url(
    ENV.REDIS_URL,
    decode_responses=True
)


async def close_redis():
    await redis_client.aclose()

