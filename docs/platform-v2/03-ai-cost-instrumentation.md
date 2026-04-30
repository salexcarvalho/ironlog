# #3 — AI cost & usage instrumentation

## Goal

Track every LLM call the API makes (currently OpenRouter, with OpenAI as
fallback, in `api/app/routers/ai.py`), record token usage and computed
cost per tenant/user, and expose a billing/usage panel in the dashboard.

## Scope

**In:**
- New table `ai_usage`:
  ```
  id (uuid, pk)
  tenant_id (fk)
  user_id (fk, nullable for system jobs)
  request_id (uuid, indexed)
  provider (text)         -- 'openrouter' | 'openai'
  model (text)
  prompt_tokens (int)
  completion_tokens (int)
  total_tokens (int)
  cost_usd (numeric(10,6))
  latency_ms (int)
  status (text)           -- 'success' | 'error' | 'fallback'
  error_code (text, nullable)
  created_at (timestamptz, default now())
  ```
  with indexes on `(tenant_id, created_at)` and `(user_id, created_at)`.
- A small `LlmClient` wrapper around the existing `httpx.AsyncClient`
  calls in `api/app/routers/ai.py` that:
  - captures `usage` from the provider response,
  - applies a `MODEL_PRICING` table (USD per 1k prompt / completion
    tokens),
  - writes one `ai_usage` row per call (success or failure),
  - works for both `_call_openrouter` and `_call_openai`, including the
    fallback path.
- New endpoints under `/ai/usage/`:
  - `GET /ai/usage/summary?from&to` — totals per model, per user, per day.
  - `GET /ai/usage/recent?limit` — paginated raw rows for the current
    tenant (admin only).
- Dashboard "AI usage" page (admin-only) with a daily cost chart, a
  per-model breakdown, and a recent-calls table.

**Out:**
- Hard quotas / throttling (separate follow-up). This issue only
  measures.
- Streaming calls — current code is non-streaming; if streaming is
  introduced later, instrumentation must be revisited.

## Dependencies

- Independent of #1/#2/#4/#6/#7.
- Best after #5 so the new endpoints have generated types from day one.

## Acceptance criteria

- [ ] Every successful or failed call from `api/app/routers/ai.py`
      produces exactly one row in `ai_usage`.
- [ ] Cost is computed from a versioned, in-repo `MODEL_PRICING` dict;
      unknown models log a warning and store `cost_usd = 0` rather than
      failing the call.
- [ ] `summary` and `recent` endpoints respect tenant scoping and admin
      role.
- [ ] An integration test patches the HTTP client to return a synthetic
      response and asserts the row is written with correct totals.
- [ ] Dashboard panel renders the chart, table, and totals; gated behind
      the existing admin-route guard.

## PR breakdown

1. **PR 3.1 — `ai_usage` migration + `LlmClient` wrapper + tests.**
   Refactor `_call_openrouter` and `_call_openai` to go through the
   wrapper. No new endpoints yet.
2. **PR 3.2 — `/ai/usage/*` endpoints + dashboard page.**

## Risks & open questions

- Pricing drift: document that `MODEL_PRICING` must be updated when a new
  model is enabled. Consider a periodic sync from OpenRouter's pricing
  endpoint as a follow-up.
- PII: do **not** store prompts or completions in `ai_usage`. Only
  metadata.
- The fallback path (OpenRouter → OpenAI) currently emits two HTTP calls
  on failure; both must be recorded with `status='fallback'` /
  `status='success'` so cost reflects reality.
