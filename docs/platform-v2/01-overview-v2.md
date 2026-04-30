# #1 — Overview v2 (funnel, period comparison, saved filters)

## Goal

Upgrade the existing `/overview` from a single static block of metrics to
an analytical surface: a configurable acquisition / engagement funnel,
period-over-period comparison, and persistent user-defined filter presets.

## Scope

**In:**
- New endpoints under `/overview/v2/`:
  - `GET /overview/v2/metrics?from&to&compare_from&compare_to&filter_id`
    — returns current values, deltas, sparkline series.
  - `GET /overview/v2/funnel?from&to&filter_id` — ordered stages with
    counts, conversion rate per step, drop-off.
  - `GET /overview/v2/saved-filters` / `POST` / `PATCH /:id` /
    `DELETE /:id` — per-user CRUD.
- New table `saved_filters(id, user_id, tenant_id, name, payload jsonb,
  is_default, created_at, updated_at)`.
- A `FilterPayload` Pydantic schema validating the JSON shape (date range
  preset, segments, exclusions, funnel stage definitions).
- Dashboard route `/overview` re-implemented:
  - Period picker with comparison toggle.
  - Funnel widget.
  - Saved-filter dropdown + "Save current view" / "Manage filters".
  - Powered by generated types from #5.

**Out:**
- Cohort analysis, retention curves — separate future issue.
- Cross-tenant comparisons.

## Dependencies

- **Blocks on #2** for snapshot performance.
- **Blocks on #5** so the new endpoints expose typed contracts the
  dashboard consumes from generated types.

## Acceptance criteria

- [ ] `/overview/v2/metrics` returns `current`, `previous`, `delta_abs`,
      `delta_pct` for every KPI.
- [ ] Funnel endpoint validates that stages form a strict subset / order
      and returns a deterministic ordering.
- [ ] Saved filters are scoped per `user_id` and `tenant_id`; an audit
      test verifies a user cannot read another user's filter.
- [ ] Dashboard renders all three (metrics, funnel, saved filters) and
      time-to-interactive on `/overview` is ≤ 1.5 s on the staging dataset.
- [ ] Existing `/overview` endpoint continues to work for one release
      window (deprecation header), then is removed in a follow-up.

## PR breakdown

1. **PR 1.1 — `saved_filters` model + CRUD endpoints + tests.**
2. **PR 1.2 — `/overview/v2/metrics` with comparison support, reading
   from #2's snapshots.**
3. **PR 1.3 — `/overview/v2/funnel` with stage validation.**
4. **PR 1.4 — Dashboard rewrite of `/overview` consuming the new
   endpoints; legacy code removal scheduled.**

## Risks & open questions

- Comparison ranges: lock down the rules (same-length window only? allow
  "previous period" auto-calc?). Recommendation: server computes
  `compare_from`/`compare_to` if omitted, defaulting to immediately
  preceding window of equal length.
- Funnel stage definitions live in the saved filter payload — keep the
  schema permissive but validated.
- Performance budget: every endpoint must complete in < 200 ms p95
  against snapshots from #2.
