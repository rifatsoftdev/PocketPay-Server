# PocketPay-Server/app/templates/sms/base.py

from app.constants import String



def sms_response(message: str) -> dict:
    return {
        "body": message.strip(),
        "sender": String.COMPANY_NAME,
    }


def sms_brand(message: str) -> str:
    return f"{String.COMPANY_NAME}: {message.strip()}"
