from fastapi import HTTPException, status
from datetime import datetime, timezone
import pytz


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


# def utc6dhaka():
#     dhaka = pytz.timezone("Asia/Dhaka")
#     return datetime.now(dhaka)


class TimezoneHelpers:
    @staticmethod
    def utcnow() -> datetime:
        return datetime.now(timezone.utc)
    
    @staticmethod
    def utc6dhaka():
        dhaka = pytz.timezone("Asia/Dhaka")
        return datetime.now(dhaka)


class Helpers:
    @staticmethod
    def authorization(authorization: str, advanced: bool = False) -> str:
        if not authorization:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Missing Authorization header"
            )

        if not authorization.startswith("Bearer "):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token format"
            )

        access_token = authorization.split(" ")[1]

        return access_token

    @staticmethod
    def print_payload(payload):
        for i, j in payload:
            print(f"{i} : {j}")

# if __name__ == "__main__":
#     print(Helpers.utc6dhaka())
    
