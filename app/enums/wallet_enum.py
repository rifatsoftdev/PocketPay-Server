from enum import Enum as PyEnum



class Note(str, PyEnum):
    pass


class WalletMode(str, PyEnum):
    NORMAL = "normal"
    CASH_NOTE = "cash_note"



class CardType(str, PyEnum):
    DEBIT = "debit"
    PREPAID = "prepaid"


class CardStatus(str, PyEnum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    BLOCKED = "blocked"
    EXPIRED = "expired"
    CANCELLED = "cancelled"
