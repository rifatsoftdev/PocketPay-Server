from celery.schedules import crontab

BEAT_SCHEDULE = {

    # Every day at 8 AM
    "daily-birthday-wishes": {
        "task": "automation.tasks.birthday.send_birthday_wishes",
        "schedule": crontab(hour=8, minute=0),
    },

    # Every day at 9 AM
    "daily-pay-later-reminders": {
        "task": "automation.tasks.pay_later.send_due_reminders",
        "schedule": crontab(hour=9, minute=0),
    },

    # Every 15 minutes
    "expired-session-cleanup": {
        "task": "automation.tasks.session.cleanup_expired_sessions",
        "schedule": crontab(minute="*/15"),
    },

    # Every 5 minutes
    "pending-notification-processing": {
        "task": "automation.tasks.notification.process_pending_notifications",
        "schedule": crontab(minute="*/5"),
    },

    # Every hour
    "hourly-maintenance": {
        "task": "automation.tasks.hourly.run_hourly_tasks",
        "schedule": crontab(minute=0),
    },

    # Every day at midnight
    "daily-maintenance": {
        "task": "automation.tasks.daily.run_daily_tasks",
        "schedule": crontab(hour=0, minute=0),
    },

    # First day of every month
    "monthly-maintenance": {
        "task": "automation.tasks.monthly.run_monthly_tasks",
        "schedule": crontab(
            day_of_month=1,
            hour=1,
            minute=0
        ),
    },
}