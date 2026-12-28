# PocketPay-Server/app/templates/push/transaction.py

from app.templates.push.base import (
    notification_response, notification_brand,
)



class TransactionPushTemplates:

    @staticmethod
    def money_sent(amount: str, currency: str, recipient: str, txn_id: str):
        return notification_response(
            title=notification_brand("Money Sent"),
            body=f"You sent {amount} {currency} to {recipient}.",
            data={
                "type": "money_sent",
                "transaction_id": txn_id,
                "screen": "transaction_details",
            },
        )

    @staticmethod
    def money_received(amount: str, currency: str, sender: str, txn_id: str):
        return notification_response(
            title=notification_brand("Money Received"),
            body=f"You received {amount} {currency} from {sender}.",
            data={
                "type": "money_received",
                "transaction_id": txn_id,
                "screen": "transaction_details",
            },
        )

    @staticmethod
    def transaction_failed(txn_id: str):
        return notification_response(
            title=notification_brand("Transaction Failed"),
            body="Your transaction could not be completed.",
            data={
                "type": "transaction_failed",
                "transaction_id": txn_id,
                "screen": "transaction_details",
            },
        )

    @staticmethod
    def transaction_reversed(amount: str, currency: str, txn_id: str):
        return notification_response(
            title=notification_brand("Transaction Reversed"),
            body=f"{amount} {currency} has been returned to your wallet.",
            data={
                "type": "transaction_reversed",
                "transaction_id": txn_id,
                "screen": "transaction_details",
            },
        )

    @staticmethod
    def refund_successful(
        name: str,
        amount: str,
        currency: str,
        txn_id: str,
        date: str,
    ):
        return notification_response(
            title=notification_brand("Refund Successful"),
            body=f"Hello {name}, your refund of {amount} {currency} was successful.",
            data={"type": "refund_successful", "transaction_id": txn_id, "date": date, "screen": "transaction_details"},
        )

    @staticmethod
    def deposit_successful(amount: str, currency: str, txn_id: str):
        return notification_response(
            title=notification_brand("Deposit Successful"),
            body=f"Your deposit of {amount} {currency} was successful.",
            data={
                "type": "deposit_successful",
                "transaction_id": txn_id,
                "screen": "transaction_details",
            },
        )

    @staticmethod
    def withdrawal_successful(amount: str, currency: str, txn_id: str):
        return notification_response(
            title=notification_brand("Withdrawal Successful"),
            body=f"Your withdrawal of {amount} {currency} was successful.",
            data={
                "type": "withdrawal_successful",
                "transaction_id": txn_id,
                "screen": "transaction_details",
            },
        )

    @staticmethod
    def withdrawal_failed(
        name: str,
        amount: str,
        currency: str,
        txn_id: str,
        reason: str,
    ):
        return notification_response(
            title=notification_brand("Withdrawal Failed"),
            body=f"Hello {name}, your withdrawal of {amount} {currency} failed. {reason}",
            data={"type": "withdrawal_failed", "transaction_id": txn_id, "screen": "transaction_details"},
        )
