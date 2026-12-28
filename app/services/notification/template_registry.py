# PocketPay-Server/app/services/notification/template_registry.py

from typing import Callable

from app.services.notification.notification_event import NotificationEvent
from app.templates import *



# Maps one notification event to the correct template function for each channel.
NOTIFICATION_TEMPLATE_REGISTRY: dict[NotificationEvent, dict[str, Callable]] = {
    # General
    NotificationEvent.GENERAL_NOTIFICATION: {
        "email": GeneralEmailTemplates.general_notification,
        "sms": GeneralSMSTemplates.general_notification,
        "push": GeneralPushTemplates.general_notification,
    },
    NotificationEvent.ACCOUNT_DELETION_REQUESTED: {
        "email": GeneralEmailTemplates.account_deletion_requested,
        "sms": GeneralSMSTemplates.account_deletion_requested,
        "push": GeneralPushTemplates.account_deletion_requested,
    },
    NotificationEvent.ACCOUNT_DELETED: {
        "email": GeneralEmailTemplates.account_deleted,
        "sms": GeneralSMSTemplates.account_deleted,
        "push": GeneralPushTemplates.account_deleted,
    },
    NotificationEvent.ACCOUNT_REACTIVATED: {
        "email": GeneralEmailTemplates.account_reactivated,
        "sms": GeneralSMSTemplates.account_reactivated,
        "push": GeneralPushTemplates.account_reactivated,
    },
    NotificationEvent.TERMS_UPDATED: {
        "email": GeneralEmailTemplates.terms_updated,
        "sms": GeneralSMSTemplates.terms_updated,
        "push": GeneralPushTemplates.terms_updated,
    },
    NotificationEvent.PRIVACY_POLICY_UPDATED: {
        "email": GeneralEmailTemplates.privacy_policy_updated,
        "sms": GeneralSMSTemplates.privacy_policy_updated,
        "push": GeneralPushTemplates.privacy_policy_updated,
    },

    # KYC
    NotificationEvent.KYC_SUBMITTED: {
        "email": KYCEmailTemplates.kyc_submitted,
        "sms": KYCSMSTemplates.kyc_submitted,
        "push": KYCPushTemplates.kyc_submitted,
    },
    NotificationEvent.KYC_UNDER_REVIEW: {
        "email": KYCEmailTemplates.kyc_under_review,
        "sms": KYCSMSTemplates.kyc_under_review,
        "push": KYCPushTemplates.kyc_under_review,
    },
    NotificationEvent.KYC_APPROVED: {
        "email": KYCEmailTemplates.kyc_approved,
        "sms": KYCSMSTemplates.kyc_approved,
        "push": KYCPushTemplates.kyc_approved,
    },
    NotificationEvent.KYC_REJECTED: {
        "email": KYCEmailTemplates.kyc_rejected,
        "sms": KYCSMSTemplates.kyc_rejected,
        "push": KYCPushTemplates.kyc_rejected,
    },
    NotificationEvent.KYC_ADDITIONAL_DOCUMENTS: {
        "email": KYCEmailTemplates.kyc_additional_documents,
        "sms": KYCSMSTemplates.kyc_additional_documents,
        "push": KYCPushTemplates.kyc_additional_documents,
    },

    # Security
    NotificationEvent.WELCOME: {
        "email": SecurityEmailTemplates.welcome,
        "sms": SecuritySMSTemplates.welcome,
        "push": SecurityPushTemplates.welcome,
    },
    NotificationEvent.VERIFICATION_OTP: {
        "email": SecurityEmailTemplates.verification_otp,
        "sms": SecuritySMSTemplates.verification_otp,
        "push": SecurityPushTemplates.verification_otp,
    },
    NotificationEvent.PASSWORD_RESET: {
        "email": SecurityEmailTemplates.password_reset,
        "sms": SecuritySMSTemplates.password_reset,
        "push": SecurityPushTemplates.password_reset,
    },
    NotificationEvent.PASSWORD_CHANGE: {
        "email": SecurityEmailTemplates.password_changed,
        "sms": SecuritySMSTemplates.password_changed,
        "push": SecurityPushTemplates.password_changed,
    },
    NotificationEvent.NEW_LOGIN_DETECTED: {
        "email": SecurityEmailTemplates.new_login_detected,
        "sms": SecuritySMSTemplates.new_login_detected,
        "push": SecurityPushTemplates.new_login_detected,
    },
    NotificationEvent.NEW_DEVICE_DETECTED: {
        "email": SecurityEmailTemplates.new_device_detected,
        "sms": SecuritySMSTemplates.new_device_detected,
        "push": SecurityPushTemplates.new_device_detected,
    },
    NotificationEvent.SUSPICIOUS_LOGIN: {
        "email": SecurityEmailTemplates.suspicious_login,
        "sms": SecuritySMSTemplates.suspicious_login,
        "push": SecurityPushTemplates.suspicious_login,
    },
    NotificationEvent.EMAIL_CHANGE: {
        "email": SecurityEmailTemplates.email_changed,
        "sms": SecuritySMSTemplates.email_changed,
        "push": SecurityPushTemplates.email_changed,
    },
    NotificationEvent.PHONE_CHANGED: {
        "email": SecurityEmailTemplates.phone_changed,
        "sms": SecuritySMSTemplates.phone_changed,
        "push": SecurityPushTemplates.phone_changed,
    },
    NotificationEvent.ACCOUNT_LOCKED: {
        "email": SecurityEmailTemplates.account_locked,
        "sms": SecuritySMSTemplates.account_locked,
        "push": SecurityPushTemplates.account_locked,
    },

    # Transaction
    NotificationEvent.MONEY_SENT: {
        "email": TransactionEmailTemplates.money_sent,
        "sms": TransactionSMSTemplates.money_sent,
        "push": TransactionPushTemplates.money_sent,
    },
    NotificationEvent.MONEY_RECEIVED: {
        "email": TransactionEmailTemplates.money_received,
        "sms": TransactionSMSTemplates.money_received,
        "push": TransactionPushTemplates.money_received,
    },
    NotificationEvent.TRANSACTION_FAILED: {
        "email": TransactionEmailTemplates.transaction_failed,
        "sms": TransactionSMSTemplates.transaction_failed,
        "push": TransactionPushTemplates.transaction_failed,
    },
    NotificationEvent.TRANSACTION_REVERSED: {
        "email": TransactionEmailTemplates.transaction_reversed,
        "sms": TransactionSMSTemplates.transaction_reversed,
        "push": TransactionPushTemplates.transaction_reversed,
    },
    NotificationEvent.REFUND_SUCCESSFUL: {
        "email": TransactionEmailTemplates.refund_successful,
        "sms": TransactionSMSTemplates.refund_successful,
        "push": TransactionPushTemplates.refund_successful,
    },
    NotificationEvent.DEPOSIT_SUCCESSFUL: {
        "email": TransactionEmailTemplates.deposit_successful,
        "sms": TransactionSMSTemplates.deposit_successful,
        "push": TransactionPushTemplates.deposit_successful,
    },
    NotificationEvent.WITHDRAWAL_SUCCESSFUL: {
        "email": TransactionEmailTemplates.withdrawal_successful,
        "sms": TransactionSMSTemplates.withdrawal_successful,
        "push": TransactionPushTemplates.withdrawal_successful,
    },
    NotificationEvent.WITHDRAWAL_FAILED: {
        "email": TransactionEmailTemplates.withdrawal_failed,
        "sms": TransactionSMSTemplates.withdrawal_failed,
        "push": TransactionPushTemplates.withdrawal_failed,
    },

    # Wallet
    NotificationEvent.WALLET_CREATED: {
        "email": WalletEmailTemplates.wallet_created,
        "sms": WalletSMSTemplates.wallet_created,
        "push": WalletPushTemplates.wallet_created,
    },
    NotificationEvent.WALLET_ACTIVATED: {
        "email": WalletEmailTemplates.wallet_activated,
        "sms": WalletSMSTemplates.wallet_activated,
        "push": WalletPushTemplates.wallet_activated,
    },
    NotificationEvent.WALLET_SUSPENDED: {
        "email": WalletEmailTemplates.wallet_suspended,
        "sms": WalletSMSTemplates.wallet_suspended,
        "push": WalletPushTemplates.wallet_suspended,
    },
    NotificationEvent.WALLET_REACTIVATED: {
        "email": WalletEmailTemplates.wallet_reactivated,
        "sms": WalletSMSTemplates.wallet_reactivated,
        "push": WalletPushTemplates.wallet_reactivated,
    },
    NotificationEvent.WALLET_LOW_BALANCE: {
        "email": WalletEmailTemplates.wallet_low_balance,
        "sms": WalletSMSTemplates.wallet_low_balance,
        "push": WalletPushTemplates.wallet_low_balance,
    },
}

