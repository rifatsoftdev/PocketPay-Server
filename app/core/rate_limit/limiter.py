# PocketPay-Server/app/core/rate_limit/limiter.py

import hashlib

from dataclasses import dataclass
from redis.asyncio import Redis

from .policy import RateLimitPolicy
from .exceptions import RateLimitExceeded, RateLimitBackendError



RATE_LIMIT_SCRIPT = """
local current = redis.call('INCR', KEYS[1])

if current == 1 then
    redis.call('PEXPIRE', KEYS[1], ARGV[1])
end

local ttl = redis.call('PTTL', KEYS[1])

if ttl < 0 then
    redis.call('PEXPIRE', KEYS[1], ARGV[1])
    ttl = tonumber(ARGV[1])
end

return {current, ttl}
"""


@dataclass(frozen=True)
class RateLimitResult:
    allowed: bool
    limit: int
    remaining: int
    retry_after: int


class RateLimiter:

    def __init__(self, redis: Redis):
        self.redis = redis

    async def check(
        self,
        identifier: str,
        policy: RateLimitPolicy
    ) -> RateLimitResult:

        identity = hashlib.sha256(
            identifier.encode()
        ).hexdigest()

        key = f"rate_limit:{policy.name}:{identity}"

        try:
            current, ttl = await self.redis.eval(
                RATE_LIMIT_SCRIPT,
                1,
                key,
                policy.window_ms
            )

        except Exception as exc:
            raise RateLimitBackendError(
                "Rate limit backend unavailable"
            ) from exc

        current = int(current)
        ttl = max(int(ttl), 0)

        result = RateLimitResult(
            allowed=current <= policy.limit,
            limit=policy.limit,
            remaining=max(policy.limit - current, 0),
            retry_after=(ttl + 999) // 1000
        )

        return result

    async def enforce(
        self,
        identifier: str,
        policy: RateLimitPolicy
    ) -> RateLimitResult:

        result = await self.check(
            identifier=identifier,
            policy=policy
        )

        if not result.allowed:
            raise RateLimitExceeded(
                limit=result.limit,
                remaining=result.remaining,
                retry_after=result.retry_after,
                scope=policy.name
            )

        return result
