# PocketPay-Server/app/templates/push/base.py

from app.constants import String



def notification_response(
    title: str,
    body: str,
    data: dict | None = None,
    image_url: str | None = None,
) -> dict:
    return {
        "title": title,
        "body": body,
        "data": data or {},
        "image_url": image_url,
    }


def notification_brand(title: str) -> str:
    return f"{String.COMPANY_NAME} | {title}"
