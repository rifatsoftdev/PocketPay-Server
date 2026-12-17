from automation.celery_app import celery_app
from automation.tasks import BaseTask


@celery_app.task(
    base=BaseTask,
    name="automation.tasks.transaction.process_transaction"
)
def process_transaction(transaction_id: str):

    # TODO:
    # 1. Load transaction using transaction_id.
    # 2. Check transaction status.
    # 3. Check idempotency key.
    # 4. Process using database transaction.
    # 5. Update transaction status.
    # 6. Create notification task.

    return {
        "success": True,
        "transaction_id": transaction_id
    }


@celery_app.task(
    base=BaseTask,
    name="automation.tasks.transaction.generate_transaction_report"
)
def generate_transaction_report(account_id: str):

    # TODO:
    # Generate account transaction report.

    return {
        "success": True,
        "account_id": account_id
    }