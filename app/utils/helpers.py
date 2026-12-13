from datetime import datetime, timezone
import pytz


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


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
    def print_payload(payload):
        for i, j in payload:
            print(f"{i} : {j}")



# if __name__ == "__main__":
#     print(Helpers.utc6dhaka())
    
