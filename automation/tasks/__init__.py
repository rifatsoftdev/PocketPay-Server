from celery import Task


class BaseTask(Task):

    autoretry_for = (Exception,)

    retry_kwargs = {
        "max_retries": 3
    }

    retry_backoff = True
    retry_backoff_max = 600

    retry_jitter = True