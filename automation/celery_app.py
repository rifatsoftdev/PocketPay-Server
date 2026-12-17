import os

from celery import Celery
from celery.signals import worker_ready

celery_app = Celery(
    "pocketpay",
    broker=os.getenv(
        "CELERY_BROKER_URL",
        "redis://localhost:6379/0"
    ),
    backend=os.getenv(
        "CELERY_RESULT_BACKEND",
        "redis://localhost:6379/1"
    ),
    include=[
        "automation.tasks.birthday",
        "automation.tasks.pay_later",
        "automation.tasks.session",
        "automation.tasks.transaction",
        "automation.tasks.notification",
        "automation.tasks.maintenance",
        "automation.tasks.daily",
        "automation.tasks.hourly",
        "automation.tasks.monthly",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",

    timezone="Asia/Dhaka",
    enable_utc=True,

    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,

    task_reject_on_worker_lost=True,

    result_expires=3600,

    task_default_queue="default",

    task_routes={
        "automation.tasks.notification.*": {
            "queue": "notifications"
        },
        "automation.tasks.birthday.*": {
            "queue": "notifications"
        },
        "automation.tasks.pay_later.*": {
            "queue": "payments"
        },
        "automation.tasks.transaction.*": {
            "queue": "payments"
        },
        "automation.tasks.session.*": {
            "queue": "maintenance"
        },
        "automation.tasks.maintenance.*": {
            "queue": "maintenance"
        },
    },
)

celery_app.autodiscover_tasks(
    ["automation.tasks"]
)


from automation.beat_schedule import BEAT_SCHEDULE

celery_app.conf.beat_schedule = BEAT_SCHEDULE