# PocketPay-Server/app/websocket/events.py

from enum import Enum



class WebSocketEvent(Enum):
    # Connection
    CONNECTED = "connection.connected"
    DISCONNECTED = "connection.disconnected"

    # Transaction
    TRANSACTION_RECEIVED = "transaction.received"
    TRANSACTION_SENT = "transaction.sent"
    TRANSACTION_FAILED = "transaction.failed"

    # Account
    ACCOUNT_LOCKED = "account.locked"
    ACCOUNT_UNLOCKED = "account.unlocked"
    SECURITY_ALERT = "account.security_alert"

    # Notification
    NOTIFICATION = "notification.new"

    # Admin
    ADMIN_ALERT = "admin.alert"
    TRANSACTION_FLAGGED = "transaction.flagged"

    # System
    SYSTEM_ANNOUNCEMENT = "system.announcement"
    SYSTEM_MAINTENANCE = "system.maintenance"

    # Heartbeat
    PING = "ping"
    PONG = "pong"
