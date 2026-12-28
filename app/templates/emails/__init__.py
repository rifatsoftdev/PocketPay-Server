# PocketPay-Server/app/templates/emails/__init__.py

from app.templates.emails.general import GeneralEmailTemplates
from app.templates.emails.kyc import KYCEmailTemplates
from app.templates.emails.security import SecurityEmailTemplates
from app.templates.emails.transaction import TransactionEmailTemplates
from app.templates.emails.wallet import WalletEmailTemplates

__all__ = [
    "GeneralEmailTemplates",
    "KYCEmailTemplates",
    "SecurityEmailTemplates",
    "TransactionEmailTemplates",
    "WalletEmailTemplates",
]
