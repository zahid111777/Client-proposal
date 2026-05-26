"""Celery application configuration.

In development (DEBUG=True or no Redis), tasks run eagerly in-process
so no Redis/Celery broker is needed. Set CELERY_BROKER_URL=memory://
in .env to use the in-memory broker.
"""

from celery import Celery

from app.config import get_settings

settings = get_settings()

_use_eager = settings.DEBUG or settings.CELERY_BROKER_URL.startswith("memory")

celery_app = Celery(
    "worker",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND if not _use_eager else None,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    # Eager mode: run tasks synchronously in the same process (no broker needed)
    task_always_eager=_use_eager,
    task_eager_propagates=_use_eager,
)

celery_app.autodiscover_tasks(["worker"])
