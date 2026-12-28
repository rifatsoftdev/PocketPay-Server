# PocketPay-Server/app/templates/sms/transaction.py

from app.templates.sms.base import sms_response, sms_brand



class TransactionSMSTemplates:

    @staticmethod
    def money_sent(amount: str, currency: str, recipient: str, txn_id: str):
        return sms_response(
            sms_brand(
                f"{amount} {currency} sent to {recipient}. "
                f"Txn ID: {txn_id}."
            )
        )

    @staticmethod
    def money_received(amount: str, currency: str, sender: str, txn_id: str):
        return sms_response(
            sms_brand(
                f"You received {amount} {currency} from {sender}. "
                f"Txn ID: {txn_id}."
            )
        )

    @staticmethod
    def transaction_failed(txn_id: str):
        return sms_response(
            sms_brand(
                f"Transaction {txn_id} failed. "
                "Check your wallet or contact support."
            )
        )

    @staticmethod
    def transaction_reversed(amount: str, currency: str, txn_id: str):
        return sms_response(
            sms_brand(
                f"{amount} {currency} has been returned to your wallet. "
                f"Txn ID: {txn_id}."
            )
        )

    @staticmethod
    def refund_successful(amount: str, currency: str, txn_id: str):
        return sms_response(
            sms_brand(
                f"Refund of {amount} {currency} completed. "
                f"Txn ID: {txn_id}."
            )
        )

    @staticmethod
    def deposit_successful(amount: str, currency: str):
        return sms_response(
            sms_brand(
                f"Your wallet deposit of {amount} {currency} was successful."
            )
        )

    @staticmethod
    def withdrawal_successful(amount: str, currency: str):
        return sms_response(
            sms_brand(
                f"Your withdrawal of {amount} {currency} was successful."
            )
        )

    @staticmethod
    def withdrawal_failed(amount: str, currency: str):
        return sms_response(
            sms_brand(
                f"Your withdrawal of {amount} {currency} failed. "
                "Contact support if needed."
            )
        )

