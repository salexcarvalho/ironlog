# Platform v2 — Breakdown

This directory captures the engineering breakdown for the seven "new system"
initiatives requested as a follow-up to the Phase 1 dashboard work. Each file
is written so that it can be pasted as-is into a GitHub issue under a single
**Platform v2** milestone.

> **Why docs and not issues?** The agent session that produced this content
> did not have permission to call the GitHub issue-creation API. Run
> [`scripts/create-platform-v2-issues.sh`](../../scripts/create-platform-v2-issues.sh)
> from a checkout with `gh auth login` already done — it creates the
> **Platform v2** milestone and all seven issues from these files in one
> command. Pass `--dry-run` first to preview.

## The seven initiatives

| # | File | Title |
|---|------|-------|
| 1 | [`01-overview-v2.md`](./01-overview-v2.md) | Overview v2 — funnel, period comparison, saved filters |
| 2 | [`02-async-preaggregation.md`](./02-async-preaggregation.md) | Async pre-aggregation with Celery + Redis |
| 3 | [`03-ai-cost-instrumentation.md`](./03-ai-cost-instrumentation.md) | AI cost & usage instrumentation |
| 4 | [`04-theming.md`](./04-theming.md) | Dark/light theme via design tokens |
| 5 | [`05-openapi-typegen.md`](./05-openapi-typegen.md) | OpenAPI → TypeScript type generation |
| 6 | [`06-mobile-responsive.md`](./06-mobile-responsive.md) | Mobile / responsive layout |
| 7 | [`07-i18n.md`](./07-i18n.md) | Internationalization (pt-BR / en) |

## Recommended sequencing

```
            ┌─ #5 OpenAPI typegen ──┐
            │                       ▼
            │           ┌─ #4 Theming ─┐
            │           ▼              ▼
            │           #7 i18n ──► #6 Mobile
            │
            └────► #2 Async pre-aggregation ──► #1 Overview v2

                          #3 AI cost (independent, after #5)
```

Rationale (mirrors the rationale in the proposal):

1. **#5 first.** Every other item adds new endpoints; we want generated types
   from day one so we don't manually patch `dashboard/src/**/types.ts` twice.
2. **#4 before #6.** The mobile sweep touches the same components as the
   theme-tokens sweep. Doing tokens first means the mobile pass picks up
   semantic colors automatically.
3. **#7 before #6.** Same reasoning — extract strings before reflowing markup.
4. **#6 after #4 and #7.** Touches markup last, once colors and copy are
   already abstracted.
5. **#2 in parallel with #4/#6/#7.** Pure backend; independent of frontend.
6. **#1 after #2.** Overview v2 needs the snapshots for acceptable latency.
7. **#3 after #5.** Independent of everything else and small enough to slot
   in whenever capacity allows.

## Cross-cutting decisions (already validated)

- **Worker stack for #2:** Celery + Redis. Both are already in
  `api/pyproject.toml` (`celery>=5.4.0`, `redis>=5.2.0`) and `redis` is in
  `docker-compose.yml`. No new infra dependency required.
- **LLM providers for #3:** OpenRouter (default) and OpenAI fallback, called
  from `api/app/routers/ai.py` via `httpx.AsyncClient`. The instrumentation
  must wrap both code paths.
- **i18n library for #7:** `react-i18next` with
  `i18next-browser-languagedetector`, pt-BR default and en fallback. Backend
  keeps Portuguese error messages with an English fallback dict keyed by
  error code.
- **Theme stack for #4:** Tailwind 3 is already in use. Migrate the palette
  to CSS variables under `:root` / `[data-theme="dark"]` and reference them
  via `tailwind.config.ts` `theme.extend.colors`.

## Per-issue template

Each file follows the same structure so the maintainer can copy and paste:

- **Goal** — one-paragraph problem statement.
- **Scope** — what is in / out.
- **Dependencies** — which other issues block it.
- **Acceptance criteria** — bulleted, testable.
- **PR breakdown** — ordered list of small PRs the issue should ship as.
- **Risks & open questions** — known unknowns.

## Status

The Phase 1 work that this plan builds on top of (command palette, toast
notifications, axios error wiring) ships in the same PR as this document.
Merge that PR before starting on Platform v2 so the new work has a clean
baseline.
