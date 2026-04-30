"""Celery worker package — async pre-aggregation infrastructure.

This module wires up the Celery application that powers background tasks
(daily snapshot recomputation, invalidation dispatch, nightly safety net).
See ``docs/platform-v2/02-async-preaggregation.md`` for the full design.

Currently only the infrastructure (Celery app + a smoke ``ping`` task) is
in place; business tasks (PRs 2.2/2.3/2.4) will land subsequently.
"""

from app.workers.celery_app import celery_app

__all__ = ["celery_app"]
