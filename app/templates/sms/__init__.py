# PocketPay-Server/app/templates/sms/__init__.py

from app.templates.sms.general import GeneralSMSTemplates
from app.templates.sms.kyc import KYCSMSTemplates
from app.templates.sms.security import SecuritySMSTemplates
from app.templates.sms.transaction import TransactionSMSTemplates
from app.templates.sms.wallet import WalletSMSTemplates



__all__ = [
    "GeneralSMSTemplates",
    "KYCSMSTemplates",
    "SecuritySMSTemplates",
    "TransactionSMSTemplates",
    "WalletSMSTemplates",
]
