from automation.celery_app import celery_app
from automation.tasks import BaseTask


@celery_app.task(
    base=BaseTask,
    name="automation.tasks.notification.send_notification"
)
def send_notification(
    account_id: str,
    title: str,
    body: str,
    notification_type: str = "general"
):

    # TODO:
    # 1. Create notification record.
    # 2. Check user's notification settings.
    # 3. Check online status.
    # 4. If online, send through WebSocket.
    # 5. Otherwise, send FCM push notification.

    return {
        "success": True,
        "account_id": account_id,
        "type": notification_type
    }


@celery_app.task(
    base=BaseTask,
    name="automation.tasks.notification.process_pending_notifications"
)
def process_pending_notifications():

    # TODO:
    # Find pending notifications.
    # Process notifications that need delivery.
    # Update delivery status.

    return {
        "success": True,
        "message": "Pending notifications processed"
    }