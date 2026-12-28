# PocketPay-Server/app/core/redis/config.py

import redis.asyncio as redis

from app.core.logger import app_logger
from app.constants import ENV



redis_client = redis.from_url(
    ENV.REDIS_URL,
    decode_responses=True
)
app_logger.info("Redis initialized successfully.")


async def close_redis():
    await redis_client.aclose()

