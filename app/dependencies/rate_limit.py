# PocketPay-Server/app/dependencies/rate_limit.py

from fastapi import Request, Depends, HTTPException

from app.core.rate_limit import (
    RateLimiter, RateLimitPolicy, RateLimitIdentifier,
    RateLimitExceeded, RateLimitBackendError
)


def get_rate_limiter(request: Request) -> RateLimiter:
    return RateLimiter(request.app.state.redis)


def rate_limit(policy: RateLimitPolicy):

    async def dependency(
        request: Request,
        limiter: RateLimiter = Depends(get_rate_limiter)
    ):

        identifier = RateLimitIdentifier.get_ip(request)

        try:
            result = await limiter.enforce(
                identifier=identifier,
                policy=policy
            )

        except RateLimitExceeded as exc:

            raise HTTPException(
                status_code=429,
                detail="Too Many Requests",
                headers={
                    "Retry-After": str(exc.retry_after),
                    "X-RateLimit-Limit": str(exc.limit),
                    "X-RateLimit-Remaining": "0"
                }
            )

        except RateLimitBackendError:

            raise HTTPException(
                status_code=503,
                detail="Rate Limit Service Unavailable"
            )

        return result

    return dependency
