# #2 — Async pre-aggregation with Celery + Redis

## Goal

Move expensive overview/analytics queries off the request path. Compute
daily snapshots in a background worker and serve `/overview` (and #1's new
endpoints) from the snapshot tables, with on-demand recomputation when the
input data changes.

## Scope

**In:**
- A new `api/app/workers/` package wiring up Celery with the existing
  `redis` service as both broker and result backend. (`celery>=5.4.0` and
  `redis>=5.2.0` are already in `api/pyproject.toml`; `redis` already runs
  in `docker-compose.yml`.)
- A `worker` service in `docker-compose.yml` running
  `celery -A app.workers worker -l info`.
- A `beat` service running `celery -A app.workers beat -l info` for the
  nightly schedule.
- New tables (Alembic migration):
  - `overview_daily_snapshot(tenant_id, date, metric, value, computed_at)`
  - `snapshot_invalidation_log(tenant_id, scope, ts)` for incremental
    refresh.
- Tasks:
  - `recompute_overview_daily(tenant_id, date)` — idempotent.
  - `enqueue_invalidations()` — runs every N minutes, scans the
    invalidation log, dispatches recomputes.
  - `nightly_full_refresh()` — safety net, recomputes the last 7 days.
- Domain events (workout created/updated/deleted, client added) write to
  `snapshot_invalidation_log` inside the same transaction.
- `/overview` endpoint switched to read from snapshots, with a fallback to
  on-the-fly computation if the snapshot is missing.

**Out:**
- Real-time streaming. Eventual consistency (~minutes) is acceptable.
- Per-user dashboards beyond what `/overview` already returns.

## Dependencies

- Independent of frontend work; can ship in parallel with #4/#6/#7.
- **Required before #1 (Overview v2)** for acceptable latency.

## Acceptance criteria

- [ ] `make up` (or `docker-compose up`) brings up `worker` and `beat`
      alongside the existing services.
- [ ] `/overview` p95 latency drops to < 100 ms in load test (vs. current
      baseline measured before this PR).
- [ ] Creating a workout invalidates the affected day's snapshot within
      one beat tick.
- [ ] Idempotency: running `recompute_overview_daily(t, d)` twice yields
      identical rows.
- [ ] Tasks have unit tests (mock the DB session); E2E test verifies that
      after writing a workout and waiting for the worker, `/overview`
      reflects it.
- [ ] CI runs the worker tests via `pytest tests/workers`.

## PR breakdown

1. **PR 2.1 — Celery infra.** Package, `compose` services, `make worker`
   target, smoke ping task. No business logic yet.
2. **PR 2.2 — snapshot tables + recompute task.** Migration, task, tests,
   manual `cli` command to backfill.
3. **PR 2.3 — invalidation log + beat schedule.** Wire writes from domain
   handlers, schedule the periodic dispatcher and the nightly full refresh.
4. **PR 2.4 — `/overview` switchover.** Read from snapshots with fallback,
   feature flag for safety, remove fallback after a soak period.

## Risks & open questions

- Multi-tenancy: `tenant_id` must be on every snapshot row and every task
  argument. Verify against the current tenant-scoping pattern in
  `api/app/core`.
- Beat duplication: pin a single `beat` instance (singleton service) to
  avoid duplicate schedules.
- Time zones: snapshots are keyed by date — define which TZ. Recommendation:
  store UTC and let the dashboard convert; document the choice.
