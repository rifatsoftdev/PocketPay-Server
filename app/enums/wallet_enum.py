from enum import Enum as PyEnum


# User Gender
class Note(str, PyEnum):
    pass


class WalletMode(str, PyEnum):
    NORMAL = "normal"
    CASH_NOTE = "cash_note"