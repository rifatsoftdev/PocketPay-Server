
import hashlib
import hmac
import secrets

from dataclasses import dataclass

from .exceptions import (
    OTPExpired,
    OTPInvalid,
    OTPLocked,
    OTPBlocked,
    OTPResendCooldown,
)
from app.core.redis import redis_manager


@dataclass
class OTPResult:
    code: str
    expires_in: int


class OTPManager:

    def __init__(
        self,
        secret: str,
        expiry: int = 300,
        max_attempts: int = 5,
        base_wait: int = 10,
        max_wait: int = 300,
        attempt_ttl: int = 900,
        resend_cooldown: int = 60,
    ):
        self.secret = secret.encode()
        self.expiry = expiry
        self.max_attempts = max_attempts
        self.base_wait = base_wait
        self.max_wait = max_wait
        self.attempt_ttl = attempt_ttl
        self.resend_cooldown = resend_cooldown

    def _keys(self, account_id: str, purpose: str):
        identity = f"{account_id}:{purpose}"

        return (
            f"otp:code:{identity}",
            f"otp:attempts:{identity}",
            f"otp:lock:{identity}",
            f"otp:cooldown:{identity}",
        )

    def _hash(self, account_id: str, purpose: str, code: str):
        message = f"{account_id}:{purpose}:{code}".encode()

        return hmac.new(
            self.secret,
            message,
            hashlib.sha256
        ).hexdigest()

    # Atomic OTP generation and storage
    ISSUE_SCRIPT = """
    local attempts = tonumber(redis.call('GET', KEYS[2]) or 0)

    if attempts >= tonumber(ARGV[3]) then
        return {-1, redis.call('TTL', KEYS[2])}
    end

    local cooldown = redis.call('PTTL', KEYS[4])

    if cooldown > 0 then
        return {0, math.ceil(cooldown / 1000)}
    end

    redis.call('SET', KEYS[1], ARGV[1], 'EX', ARGV[2])
    redis.call('SET', KEYS[4], '1', 'PX', ARGV[4])

    return {1, ARGV[2]}
    """

    # Atomic OTP verification
    VERIFY_SCRIPT = """
    local otp = redis.call('GET', KEYS[1])

    if not otp then
        return {0, 0, 0}
    end

    local attempts = tonumber(redis.call('GET', KEYS[2]) or 0)

    if attempts >= tonumber(ARGV[3]) then
        return {-2, redis.call('TTL', KEYS[2]), attempts}
    end

    local lock = redis.call('PTTL', KEYS[3])

    if lock > 0 then
        return {-1, math.ceil(lock / 1000), attempts}
    end

    if otp == ARGV[1] then
        redis.call('DEL', KEYS[1], KEYS[2], KEYS[3])
        return {1, 0, attempts}
    end

    attempts = redis.call('INCR', KEYS[2])

    if attempts == 1 then
        redis.call('EXPIRE', KEYS[2], ARGV[4])
    end

    if attempts >= tonumber(ARGV[3]) then
        local remaining = redis.call('PTTL', KEYS[1])
        redis.call('SET', KEYS[3], '1', 'PX', remaining)
        return {-2, math.ceil(remaining / 1000), attempts}
    end

    local wait = math.min(
        tonumber(ARGV[5]) * (2 ^ (attempts - 1)),
        tonumber(ARGV[6])
    )

    redis.call('SET', KEYS[3], '1', 'EX', wait)

    return {0, wait, attempts}
    """

    async def generate(
        self,
        account_id: str,
        purpose: str,
        digits: int = 6,
    ) -> OTPResult:

        if not account_id or not purpose:
            raise ValueError("account_id and purpose are required")

        if not 4 <= digits <= 8:
            raise ValueError("OTP digits must be between 4 and 8")

        code = str(secrets.randbelow(10 ** digits)).zfill(digits)

        otp_key, attempts_key, lock_key, cooldown_key = self._keys(
            account_id, purpose
        )

        hashed = self._hash(account_id, purpose, code)

        result = await self.redis.eval(
            self.ISSUE_SCRIPT,
            4,
            otp_key,
            attempts_key,
            lock_key,
            cooldown_key,
            hashed,
            self.expiry,
            self.max_attempts,
            self.resend_cooldown * 1000,
        )

        status, retry_after = result

        if status == -1:
            raise OTPBlocked(retry_after)

        if status == 0:
            raise OTPResendCooldown(retry_after)

        return OTPResult(
            code=code,
            expires_in=self.expiry,
        )

    async def verify(
        self,
        account_id: str,
        purpose: str,
        code: str,
    ) -> bool:

        otp_key, attempts_key, lock_key, _ = self._keys(
            account_id, purpose
        )

        hashed = self._hash(account_id, purpose, code)

        result = await self.redis.eval(
            self.VERIFY_SCRIPT,
            3,
            otp_key,
            attempts_key,
            lock_key,
            hashed,
            self.expiry,
            self.max_attempts,
            self.attempt_ttl,
            self.base_wait,
            self.max_wait,
        )

        status, retry_after, attempts = result

        if status == 1:
            return True

        if status == -2:
            raise OTPBlocked(retry_after)

        if status == -1:
            raise OTPLocked(retry_after)

        if status == 0 and attempts == 0:
            raise OTPExpired()

        raise OTPInvalid(
            attempts=attempts,
            retry_after=retry_after,
        )
