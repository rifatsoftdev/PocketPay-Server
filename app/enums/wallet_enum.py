# PocketPay-Server/app/enums/wallet_enum.py

from enum import Enum as PyEnum



class Note(str, PyEnum):
    pass


class WalletMode(str, PyEnum):
    NORMAL = "normal"
    CASH_NOTE = "cash_note"

