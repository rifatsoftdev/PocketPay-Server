from automation.celery_app import celery_app
from automation.tasks import BaseTask


@celery_app.task(
    base=BaseTask,
    name="automation.tasks.birthday.send_birthday_wishes"
)
def send_birthday_wishes():

    # TODO:
    # 1. Find users whose birthday is today.
    # 2. Check whether a wish was already sent.
    # 3. Create notification.
    # 4. Send push notification / email.
    # 5. Save delivery record.

    return {
        "success": True,
        "message": "Birthday task executed"
    }