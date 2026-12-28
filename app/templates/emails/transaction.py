# PocketPay-Server/app/templates/emails/transaction.py

from app.templates.emails.base import (
    email_response, content_wrapper, heading,
    paragraph, info_box, small_note,
)



class TransactionEmailTemplates:

    @staticmethod
    def money_sent(
        name: str,
        recipient: str,
        amount: str,
        currency: str,
        txn_id: str,
        date: str,
        fee: str = "0.00",
    ):
        content = (
            heading("Payment Sent Successfully")
            + paragraph(f"Hello, {name}. Your payment was successfully sent.")
            + info_box({
                "Recipient": recipient,
                "Amount": f"{amount} {currency}",
                "Transaction Fee": f"{fee} {currency}",
                "Transaction ID": txn_id,
                "Date": date,
                "Status": "Completed",
            })
            + small_note(
                "If you did not authorize this transaction, "
                "contact PocketPay support immediately."
            )
        )

        return email_response(
            "Payment Sent Successfully - PocketPay",
            content_wrapper(content),
        )

    @staticmethod
    def money_received(
        name: str,
        sender: str,
        amount: str,
        currency: str,
        txn_id: str,
        date: str,
    ):
        content = (
            heading("Money Received!")
            + paragraph(f"Hello, {name}. You have received money in your PocketPay wallet.")
            + info_box({
                "Sender": sender,
                "Amount": f"{amount} {currency}",
                "Transaction ID": txn_id,
                "Date": date,
                "Status": "Completed",
            })
            + small_note("Thank you for using PocketPay.")
        )

        return email_response(
            "Money Received - PocketPay",
            content_wrapper(content),
        )

    @staticmethod
    def transaction_failed(
        name: str,
        amount: str,
        currency: str,
        txn_id: str,
        reason: str,
        date: str,
    ):
        content = (
            heading("Transaction Failed")
            + paragraph(f"Hello, {name}. Unfortunately, your transaction could not be completed.")
            + info_box({
                "Amount": f"{amount} {currency}",
                "Transaction ID": txn_id,
                "Reason": reason,
                "Date": date,
                "Status": "Failed",
            })
            + small_note(
                "If any amount was deducted, check your wallet balance "
                "or contact support."
            )
        )

        return email_response(
            "Transaction Failed - PocketPay",
            content_wrapper(content),
        )

    @staticmethod
    def transaction_reversed(
        name: str,
        amount: str,
        currency: str,
        txn_id: str,
        date: str,
    ):
        content = (
            heading("Transaction Reversed")
            + paragraph(
                f"Hello, {name}. Your transaction has been reversed. "
                "The applicable amount has been returned to your wallet."
            )
            + info_box({
                "Amount": f"{amount} {currency}",
                "Transaction ID": txn_id,
                "Date": date,
                "Status": "Reversed",
            })
        )

        return email_response(
            "Transaction Reversed - PocketPay",
            content_wrapper(content),
        )

    @staticmethod
    def refund_successful(
        name: str,
        amount: str,
        currency: str,
        txn_id: str,
        date: str,
    ):
        content = (
            heading("Refund Successful")
            + paragraph(f"Hello, {name}. Your refund has been processed successfully.")
            + info_box({
                "Refund Amount": f"{amount} {currency}",
                "Transaction ID": txn_id,
                "Date": date,
                "Status": "Refunded",
            })
        )

        return email_response(
            "Refund Successful - PocketPay",
            content_wrapper(content),
        )

    @staticmethod
    def deposit_successful(
        name: str,
        amount: str,
        currency: str,
        txn_id: str,
        date: str,
    ):
        content = (
            heading("Deposit Successful")
            + paragraph(f"Hello, {name}. Your wallet deposit has been completed.")
            + info_box({
                "Amount": f"{amount} {currency}",
                "Transaction ID": txn_id,
                "Date": date,
                "Status": "Completed",
            })
        )

        return email_response(
            "Deposit Successful - PocketPay",
            content_wrapper(content),
        )

    @staticmethod
    def withdrawal_successful(
        name: str,
        amount: str,
        currency: str,
        txn_id: str,
        date: str,
        fee: str = "0.00",
    ):
        content = (
            heading("Withdrawal Successful")
            + paragraph(f"Hello, {name}. Your withdrawal has been processed.")
            + info_box({
                "Amount": f"{amount} {currency}",
                "Fee": f"{fee} {currency}",
                "Transaction ID": txn_id,
                "Date": date,
                "Status": "Completed",
            })
        )

        return email_response(
            "Withdrawal Successful - PocketPay",
            content_wrapper(content),
        )

    @staticmethod
    def withdrawal_failed(
        name: str,
        amount: str,
        currency: str,
        txn_id: str,
        reason: str,
    ):
        content = (
            heading("Withdrawal Failed")
            + paragraph(f"Hello, {name}. Your withdrawal could not be completed.")
            + info_box({
                "Amount": f"{amount} {currency}",
                "Transaction ID": txn_id,
                "Reason": reason,
                "Status": "Failed",
            })
            + small_note("Contact support if you need further assistance.")
        )

        return email_response(
            "Withdrawal Failed - PocketPay",
            content_wrapper(content),
        )

