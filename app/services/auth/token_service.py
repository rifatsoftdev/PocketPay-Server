from datetime import datetime, timedelta, timezone
from jose import JWTError, jwt

from app.core.logger import app_logger
from app.constants import ENV


class TokenGenerators:
    def __init__(self):
        self.SECRET_KEY = ENV.JWT_SECRET_KEY
        self.ALGORITHM = ENV.JWT_ALGORITHM

    def _create_token(
        self,
        payload: dict,
        expire_day: float = 0,
        expire_min: float = 0
    ) -> str:
        to_encode = payload.copy()
        now = datetime.now(timezone.utc)
        expire = now + timedelta(days=expire_day, minutes=expire_min)
        to_encode.update({"exp": expire, "iat": now})
        
        return jwt.encode(to_encode, self.SECRET_KEY, algorithm=self.ALGORITHM)
        
    def _decode_token(
        self,
        token: str,
        audience: str | None = None,
        issuer: str | None = None
    ) -> dict | None:
        try:
            return jwt.decode(
                token,
                self.SECRET_KEY,
                algorithms=[self.ALGORITHM],
                audience=audience,
                issuer=issuer,
                options={
                    "require_exp": True,
                    "require_iat": True,
                    "require_sub": True
                }
            )
        
        except JWTError as e:
            app_logger.debug("Token decode rejected: error_type=%s", type(e).__name__)
            return None
    

class TokenService(TokenGenerators):
    def __init__(self):
        super().__init__()

    def create_access_token(
        self,
        account_id: str,
        token_id: str,
        session_id: str
    ) -> str:
        return self._create_token(
            payload={
                "sub": account_id,
                "iss": "pocketpay.dting.online",
                "aud": "pocketpay-api",
                "jti": token_id,
                "type": "access",
                "sid": session_id
            },
            expire_min=ENV.JWT_ACCESS_EXPIRE_MIN
        )

    def create_refresh_token(
        self,
        token_id: str,
        account_id: str,
        session_id: str,
        device_uuid: str
    ) -> str:
        return self._create_token(
            payload={
                "sub": account_id,
                "jti": token_id,
                "type": "refresh",
                "sid": session_id,
                "device_uuid": device_uuid
            },
            expire_day=ENV.JWT_REFRESH_EXPIRE_DAY
        )

    def create_password_reset_token(
        self,
        token_id: str,
        account_id: str
    ) -> str:
        return self._create_token(
            payload={
                "jti": token_id,
                "sub": account_id,
                "type": "password_reset"
            },
            expire_min=ENV.JWT_PASS_RST_TOKEN_EXPIRE_MIN
        )

    def create_otp_verification_token(
        self,
        challenge_id: str,
        account_id: str,
        purpose: str,
        channel: str
     ) -> str:
        return self._create_token(
            payload={
                "jti": challenge_id,
                "sub": account_id,
                "type": "otp_verification",
                "purpose": purpose,
                "channel": channel
            },
            expire_min=ENV.JWT_OTP_TOKEN_EXPIRE_MIN
        )

    def decode_token(
        self,
        token: str,
        audience: str | None = None,
        issuer: str | None = None
    ) -> dict | None:
        return self._decode_token(
            token=token,
            audience=audience,
            issuer=issuer
        )

