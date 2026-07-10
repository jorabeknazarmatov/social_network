from celery import Celery
from celery.schedules import crontab

from app.core.config import settings

celery_app = Celery(
    "mini_social",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=["app.worker.tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
)

# Periodic tasks (Celery beat). Runs the unverified-user cleanup every hour.
celery_app.conf.beat_schedule = {
    "cleanup-unverified-users": {
        "task": "app.worker.tasks.cleanup_unverified_users",
        "schedule": crontab(minute=0),  # top of every hour
    },
}
