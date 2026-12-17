from automation.celery_app import celery_app
from automation.tasks import BaseTask


@celery_app.task(
    base=BaseTask,
    name="automation.tasks.monthly.run_monthly_tasks"
)
def run_monthly_tasks():

    # TODO:
    # 1. Generate monthly transaction reports.
    # 2. Generate monthly account statements.
    # 3. Calculate monthly service charges.
    # 4. Generate admin reports.
    # 5. Archive eligible historical records.

    return {
        "success": True,
        "message": "Monthly tasks completed"
    }