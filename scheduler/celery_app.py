"""Celery application."""
from celery import Celery
from celery.schedules import crontab
from config import settings

celery_app = Celery(
    "mnemosyne",
    broker=settings.celery_broker_url,
    backend=settings.redis_url,
    include=["scheduler.tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    beat_schedule={
        "recompute-decay-daily": {
            "task": "scheduler.tasks.recompute_decay_states",
            "schedule": crontab(hour=2, minute=0),
        },
    },
)
