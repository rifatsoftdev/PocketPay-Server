# PocketPay-Server/app/enums/settings_enum.py

from enum import Enum as PyEnum



class DeviceTheme(str, PyEnum):
    DARK = "dark"
    LIGHT = "light"
    SYSTEM = "system"
