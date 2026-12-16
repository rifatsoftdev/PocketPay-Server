
from app.templates.emails.authentication import AuthenticationEmail
from app.templates.emails.security import SecurityEmail
from app.templates.emails.transaction import TransactionEmail
from app.templates.emails.kyc import KYCEmail
from app.templates.emails.wallet import WalletEmail
from app.templates.emails.general import GeneralEmail

__all__ = [
    "AuthenticationEmail",
    "SecurityEmail",
    "TransactionEmail",
    "KYCEmail",
    "WalletEmail",
    "GeneralEmail",
]
