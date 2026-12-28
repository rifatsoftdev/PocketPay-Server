# PocketPay-Server/app/core/rate_limit/policy.py

from dataclasses import dataclass



@dataclass(frozen=True)
class RateLimitPolicy:
    name: str
    limit: int
    window_seconds: int

    @property
    def window_ms(self) -> int:
        return self.window_seconds * 1000


# Authentication
LOGIN_LIMIT = RateLimitPolicy(
    name="login",
    limit=5,
    window_seconds=60
)

OTP_SEND_LIMIT = RateLimitPolicy(
    name="otp_send",
    limit=3,
    window_seconds=60
)

OTP_VERIFY_LIMIT = RateLimitPolicy(
    name="otp_verify",
    limit=5,
    window_seconds=60
)

PASSWORD_RESET_LIMIT = RateLimitPolicy(
    name="password_reset",
    limit=3,
    window_seconds=60
)

# General API
DEFAULT_LIMIT = RateLimitPolicy(
    name="default",
    limit=10,
    window_seconds=60
)
