# PocketPay-Server/app/core/rate_limit/identifiers.py

from fastapi import Request



class RateLimitIdentifier:

    @staticmethod
    def get_ip(request: Request) -> str:
        if request.client:
            return request.client.host

        return "unknown"

    @staticmethod
    def get_user(request: Request) -> str:
        user = getattr(request.state, "user", None)

        if user:
            return str(user.account_id)

        return RateLimitIdentifier.get_ip(request)

    @staticmethod
    def get_device(request: Request) -> str:
        device_id = request.headers.get("X-Device-UUID")

        if device_id:
            return device_id

        return RateLimitIdentifier.get_ip(request)

    @staticmethod
    def get_account(account_id: str) -> str:
        return str(account_id)
