# PocketPay-Server/app/services/notification/notification_event.py

from enum import Enum



class NotificationEvent(Enum):
    # General Templates
    GENERAL_NOTIFICATION = "general_notification"
    ACCOUNT_DELETION_REQUESTED = "account_deletion_requested"
    ACCOUNT_DELETED = "account_deleted"
    ACCOUNT_REACTIVATED = "account_reactivated"
    TERMS_UPDATED = "terms_updated"
    PRIVACY_POLICY_UPDATED = "privacy_policy_updated"

    # KYC Enum
    KYC_SUBMITTED = "kyc_submitted"
    KYC_UNDER_REVIEW = "kyc_under_review"
    KYC_APPROVED = "kyc_approved"
    KYC_REJECTED = "kyc_rejected"
    KYC_ADDITIONAL_DOCUMENTS = "kyc_additional_documents"

    # Security Enum
    WELCOME = "welcome"
    VERIFICATION_OTP = "verification_otp"
    PASSWORD_RESET = "password_reset"
    PASSWORD_CHANGE = "password_change"
    NEW_LOGIN_DETECTED = "new_login_detected"
    NEW_DEVICE_DETECTED = "new_device_detected"
    SUSPICIOUS_LOGIN = "suspicious_login"
    EMAIL_CHANGE = "email_change"
    PHONE_CHANGED = "phone_changed"
    ACCOUNT_LOCKED = "account_locked"
    # ACCOUNT_UNLOCKED = "account_unlocked"
    # LINK_GOOGLE = "link_google"
    # RECOVERY_CODE_GENERATED = "recovery_code_generated"
    # API_KEY_CREATED = "api_key_created"
    # API_KEY_REVOKED = "api_key_revoked"

    # Transaction Enum
    MONEY_SENT = "money_sent"
    MONEY_RECEIVED = "money_received"
    TRANSACTION_FAILED = "transaction_failed"
    TRANSACTION_REVERSED = "transaction_reversed"
    REFUND_SUCCESSFUL = "refund_successful"
    DEPOSIT_SUCCESSFUL = "deposit_successful"
    WITHDRAWAL_SUCCESSFUL = "withdrawal_successful"
    WITHDRAWAL_FAILED = "withdrawal_failed"

    # Wallet Enum
    WALLET_CREATED = "wallet_created"
    WALLET_ACTIVATED = "wallet_activated"
    WALLET_SUSPENDED = "wallet_suspended"
    WALLET_REACTIVATED = "wallet_reactivated"
    WALLET_LOW_BALANCE = "wallet_low_balance"

