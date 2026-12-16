
from app.templates.notifications.base import (
    notification_response,
    notification_brand,
)


class TransactionNotification:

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
