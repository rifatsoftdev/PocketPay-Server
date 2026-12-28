# PocketPay-Server/app/templates/push/__init__.py

from app.templates.push.general import GeneralPushTemplates
from app.templates.push.kyc import KYCPushTemplates
from app.templates.push.security import SecurityPushTemplates
from app.templates.push.transaction import TransactionPushTemplates
from app.templates.push.wallet import WalletPushTemplates



__all__ = [
    "GeneralPushTemplates",
    "KYCPushTemplates",
    "SecurityPushTemplates",
    "TransactionPushTemplates",
    "WalletPushTemplates",
]
