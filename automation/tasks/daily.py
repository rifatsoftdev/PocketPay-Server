from celery import group

from automation.celery_app import celery_app
from automation.tasks.maintenance import (
    cleanup_old_records,
    database_backup,
)


@celery_app.task(
    name="automation.tasks.daily.run_daily_tasks"
)
def run_daily_tasks():

    job = group(
        cleanup_old_records.s(),
        database_backup.s(),
    )

    result = job.apply_async()

    return {
        "success": True,
        "group_id": result.id,
    }