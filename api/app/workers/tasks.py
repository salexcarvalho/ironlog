"""Celery tasks.

Smoke task only for now (PR 2.1 in ``docs/platform-v2/02-async-preaggregation.md``).
Business tasks (``recompute_overview_daily``, ``enqueue_invalidations``,
``nightly_full_refresh``) will land in PRs 2.2/2.3.
"""

from __future__ import annotations

from app.workers.celery_app import celery_app


@celery_app.task(name="ironlog.ping")
def ping() -> str:
    """Health-check task. Returns ``"pong"`` so that
    ``celery -A app.workers call ironlog.ping`` confirms broker/worker wiring.
    """
    return "pong"
