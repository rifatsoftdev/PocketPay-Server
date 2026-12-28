# PocketPay-Server/app/enums/global_enum.py

from enum import Enum as PyEnum



class ActivityStatus(str, PyEnum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    PENDING = "pending"
    BLOCKED = "blocked"
