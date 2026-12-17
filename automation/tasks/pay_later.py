from automation.celery_app import celery_app
from automation.tasks import BaseTask


@celery_app.task(
    base=BaseTask,
    name="automation.tasks.pay_later.send_due_reminders"
)
def send_due_reminders():

    # TODO:
    # 1. Find unpaid Pay Later records.
    # 2. Check due date.
    # 3. Check reminder history.
    # 4. Send notification.
    # 5. Save reminder record.

    return {
        "success": True,
        "message": "Pay later reminders processed"
    }


@celery_app.task(
    base=BaseTask,
    name="automation.tasks.pay_later.check_overdue_payments"
)
def check_overdue_payments():

    # TODO:
    # Find overdue payments.
    # Update overdue status.
    # Notify users.

    return {
        "success": True,
        "message": "Overdue payments checked"
    }