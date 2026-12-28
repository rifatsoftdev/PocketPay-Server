# PocketPay-Server/app/core/rate_limit/exceptions.py



class RateLimitExceeded(Exception):

    def __init__(
        self,
        limit: int,
        remaining: int,
        retry_after: int,
        scope: str
    ):
        self.limit = limit
        self.remaining = remaining
        self.retry_after = retry_after
        self.scope = scope

        super().__init__(
            f"Rate limit exceeded for {scope}"
        )


class RateLimitBackendError(Exception):
    """Raised when rate limit storage is unavailable."""
