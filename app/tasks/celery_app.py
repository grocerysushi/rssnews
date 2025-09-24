from celery import Celery
from ..config import settings

celery_app = Celery(
    "rss_aggregator",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=["app.tasks.feed_tasks"]
)

# Celery configuration
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    result_expires=3600,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30 minutes
    task_soft_time_limit=25 * 60,  # 25 minutes
    worker_max_tasks_per_child=1000,
    worker_disable_rate_limits=True,
    beat_schedule={
        "process-all-feeds": {
            "task": "app.tasks.feed_tasks.process_all_feeds",
            "schedule": settings.feed_update_interval,
        },
        "cleanup-old-articles": {
            "task": "app.tasks.feed_tasks.cleanup_old_articles",
            "schedule": 86400,  # Daily
        },
    }
)