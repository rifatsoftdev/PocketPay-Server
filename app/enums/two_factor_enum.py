# PocketPay-Server/app/enums/two_factor_enum.py

from enum import Enum as PyEnum



class TwoFactorType(str, PyEnum):
    TOTP = "totp"
    EMAIL = "email"
    SMS = "sms"

