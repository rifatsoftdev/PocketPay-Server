# PocketPay-Server/app/enums/transactions_enum.py

from enum import Enum as PyEnum



class TransactionType(str, PyEnum):
    DEPOSIT = "deposit"
    WITHDRAW = "withdraw"
    SEND_MONEY = "send_money"
    PAYMENT = "payment"
    BILL_PAYMENT = "bill_payment"
    EDUCATION_FEE = "education_fee"
    MOBILE_RECHARGE = "mobile_recharge"
    DONATION = "donation"
    REWARD = "reward"
    CASHBACK = "cashback"
    REFUND = "refund"
    REVERSAL = "reversal"


class TransactionMethod(str, PyEnum):
    INTERNAL = "internal"
    EXTERNAL = "external"
    BANK = "bank"
    MFS = "mfs"
    AGENT = "agent"
    MERCHANT = "merchant"


class FeeType(str, PyEnum):
    SERVICE_FEE = "service_fee"
    TRANSFER_FEE = "transfer_fee"
    WITHDRAWAL_FEE = "withdrawal_fee"
    DEPOSIT_FEE = "deposit_fee"
    PROCESSING_FEE = "processing_fee"
    CONVENIENCE_FEE = "convenience_fee"
    VAT = "vat"


class FeePayer(str, PyEnum):
    SENDER = "sender"
    RECEIVER = "receiver"
    MERCHANT = "merchant"
    SPLIT = "split"
    PLATFORM = "platform"


class FeeCalculationType(str, PyEnum):
    FIXED = "fixed"
    PERCENTAGE = "percentage"
    FIXED_AND_PERCENTAGE = "fixed_and_percentage"


class TransactionStatus(str, PyEnum):
    PENDING = "pending"
    SUCCESS = "success"
    FAILED = "failed"
    CANCELLED = "cancelled"
    REFUNDED = "refunded"


class TransactionDirection(str, PyEnum):
    DEBIT = "debit"
    CREDIT = "credit"


class BillCategory(str, PyEnum):
    INTERNET = "internet"
    ELECTRICITY = "electricity"
    WATER = "water"
    GAS = "gas"
    ECOMMERCE = "ecommerce"
    RENT = "rent"
    FOOD = "food"
    TRAVEL = "travel"
    MERCHANT = "merchant"
    TV = "tv"
    TELEPHONE = "telephone"
    OTHER = "other"


