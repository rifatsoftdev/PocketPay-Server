
from app.templates.sms.authentication import AuthenticationSMS
from app.templates.sms.security import SecuritySMS
from app.templates.sms.transaction import TransactionSMS
from app.templates.sms.kyc import KYCSMS
from app.templates.sms.wallet import WalletSMS
from app.templates.sms.general import GeneralSMS

__all__ = [
    "AuthenticationSMS",
    "SecuritySMS",
    "TransactionSMS",
    "KYCSMS",
    "WalletSMS",
    "GeneralSMS",
]
