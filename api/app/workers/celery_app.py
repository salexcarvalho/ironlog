"""Celery application factory.

Uses the existing Redis service (``REDIS_URL``) as both broker and result
backend. The application is exposed as ``app.workers.celery_app`` so that
``celery -A app.workers worker`` and ``celery -A app.workers beat`` can
discover it via the package re-export.
"""

from __future__ import annotations

from celery import Celery

from app.core.config import settings


def _build_celery_app() -> Celery:
    broker_url = settings.redis_url
    backend_url = settings.redis_url

    app = Celery(
        "ironlog",
        broker=broker_url,
        backend=backend_url,
        include=["app.workers.tasks"],
    )

    # Conservative defaults — tasks should be short, idempotent and safe to
    # retry. Tighter knobs (rate limits, queues) will be tuned per-task in
    # later PRs.
    app.conf.update(
        task_acks_late=True,
        task_reject_on_worker_lost=True,
        task_time_limit=300,
        task_soft_time_limit=240,
        worker_prefetch_multiplier=1,
        broker_connection_retry_on_startup=True,
        timezone="UTC",
        enable_utc=True,
    )

    return app


celery_app = _build_celery_app()
