# PocketPay-Server/app/utils/generators.py

import random
import secrets
import string
import uuid

from datetime import datetime



class Generators:

    @staticmethod
    def generate_id(type: str) -> str:
        uid = uuid.uuid4().hex.upper()

        prefixes = {
            "admin": "ADM",
            "user": "USR",
            "bank": "BNK",
            "organization": "ORG",
            "country": "CNT",
            "operator": "OPR",
            "wallet": "WAL",
            "dev": "DEV"
        }

        return prefixes.get(type, "GEN") + uid

    @staticmethod
    def generate_transaction_id() -> str:
        """Generate a unique transaction ID."""
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        random_suffix = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))

        return f"TXN{timestamp}{random_suffix}"

    @staticmethod
    def generate_account_number() -> str:
        """Generate a 12-digit account number."""
        return str(secrets.randbelow(900_000_000_000) + 100_000_000_000)

    @staticmethod
    def generate_otp() -> str:
        """Generate a 6-digit OTP."""
        return str(secrets.randbelow(900000) + 100000)

    @staticmethod
    def generate_session_id() -> str:
        return str(uuid.uuid4())

    @staticmethod
    def generate_registration_id() -> str:
        return str(uuid.uuid4())

    @staticmethod
    def generate_biller_id() -> str:
        return str(uuid.uuid4())

    @staticmethod
    def generate_agent_id() -> str:
        return str(uuid.uuid4())

    @staticmethod
    def generate_merchant_id() -> str:
        return str(uuid.uuid4())

    @staticmethod
    def generate_notification_id() -> str:
        return str(uuid.uuid4())

    @staticmethod
    def generate_token_id() -> str:
        return str(uuid.uuid4())

    @staticmethod
    def generate_card_id() -> str:
        return str(uuid.uuid4())



# if __name__ == "__main__":
#     print(Generators.generate_id("country"))
