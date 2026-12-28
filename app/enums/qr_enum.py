# PocketPay-Server/app/enums/qr_enum.py

from enum import Enum



class QRType(str, Enum):
    PERSONAL = "personal"
    AGENT = "agent"
    MERCHANT = "merchant"
    BILLER = "biller"
    DONATION = "donation"
    SUBSCRIPTION = "subscription"
    