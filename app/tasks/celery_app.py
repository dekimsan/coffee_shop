"""
Celery configuration.
Redis is used as both the broker and result backend.
"""

from celery import Celery
from celery.schedules import crontab

from app.config import settings

# Create Celery instance
celery_app = Celery(
    "coffee_shop",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
)

# Settings
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    # Auto-discover tasks
    imports=["app.tasks.cleanup"],
)

# Periodic task schedule (Celery Beat)
celery_app.conf.beat_schedule = {
    # Clean up unverified users daily at 03:00 UTC
    "cleanup-unverified-users": {
        "task": "app.tasks.cleanup.cleanup_unverified_users",
        "schedule": crontab(hour=3, minute=0),
    },
}
