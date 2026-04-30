"""LLM client skeleton — usage & cost instrumentation.

This is the PR 3.1 foundation from
``docs/platform-v2/03-ai-cost-instrumentation.md``. The wrapper currently
only exposes the pricing table and a cost-calculation helper; the actual
HTTP integration (refactor of ``_call_openrouter`` / ``_call_openai`` in
``app/routers/ai.py``) and persistence into the ``ai_usage`` table will
land in a follow-up PR together with the Alembic migration.

PII rule: do **not** log or persist prompts/completions through this
wrapper. Only metadata (model, token counts, cost, latency, status).
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from typing import Final

from app.core.logger import logger

# ── Pricing ──────────────────────────────────────────────────────────────────
# USD per 1k tokens. Versioned in-repo: bump these values when adding or
# enabling a new model. Unknown models fall back to zero cost with a warning
# (per acceptance criteria) — they must NOT raise.
#
# Sources to be kept in sync manually for now:
#   - https://openrouter.ai/models
#   - https://openai.com/api/pricing/

ModelKey = str


@dataclass(frozen=True)
class ModelPrice:
    prompt_per_1k: Decimal
    completion_per_1k: Decimal


MODEL_PRICING: Final[dict[ModelKey, ModelPrice]] = {
    # OpenAI
    "gpt-4o-mini": ModelPrice(Decimal("0.00015"), Decimal("0.00060")),
    "gpt-4o": ModelPrice(Decimal("0.00250"), Decimal("0.01000")),
    # OpenRouter slugs (provider/model)
    "openai/gpt-4o-mini": ModelPrice(Decimal("0.00015"), Decimal("0.00060")),
    "openai/gpt-4o": ModelPrice(Decimal("0.00250"), Decimal("0.01000")),
    "anthropic/claude-3.5-sonnet": ModelPrice(Decimal("0.00300"), Decimal("0.01500")),
    "meta-llama/llama-3.1-70b-instruct": ModelPrice(Decimal("0.00059"), Decimal("0.00079")),
}


def compute_cost_usd(model: str, prompt_tokens: int, completion_tokens: int) -> Decimal:
    """Compute USD cost for a call given token counts.

    Returns ``Decimal("0")`` and emits a warning when the model is not
    listed in :data:`MODEL_PRICING` so that a missing entry never breaks an
    AI request — it only produces inaccurate (zero) accounting until the
    table is updated.
    """
    price = MODEL_PRICING.get(model)
    if price is None:
        logger.warning(
            "ai.cost.unknown_model",
            extra={"model": model, "prompt_tokens": prompt_tokens, "completion_tokens": completion_tokens},
        )
        return Decimal("0")

    prompt_cost = (Decimal(prompt_tokens) / Decimal(1000)) * price.prompt_per_1k
    completion_cost = (Decimal(completion_tokens) / Decimal(1000)) * price.completion_per_1k
    # Quantize to micro-USD (matches the planned `numeric(10, 6)` column).
    return (prompt_cost + completion_cost).quantize(Decimal("0.000001"))


# ── Usage record ─────────────────────────────────────────────────────────────


@dataclass
class AIUsageRecord:
    """In-memory representation of a single LLM call.

    Persisted to the ``ai_usage`` table by :class:`LlmClient` in a follow-up
    PR (after the Alembic migration lands). For now the dataclass exists so
    test code and the future migration can already share a stable shape.
    """

    request_id: str
    tenant_id: str | None
    user_id: str | None
    provider: str  # 'openrouter' | 'openai'
    model: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    cost_usd: Decimal
    latency_ms: int
    status: str  # 'success' | 'error' | 'fallback'
    error_code: str | None = None


# ── Client skeleton ──────────────────────────────────────────────────────────


class LlmClient:
    """Thin wrapper that will own all HTTP traffic to LLM providers.

    The constructor accepts an optional ``httpx.AsyncClient`` for tests but
    no network method is wired yet — see the module docstring for scope.
    """

    def __init__(self, *, http_client=None) -> None:  # noqa: ANN001 — typing optional dep at runtime
        self._http = http_client

    @staticmethod
    def cost(model: str, prompt_tokens: int, completion_tokens: int) -> Decimal:
        """Convenience re-export of :func:`compute_cost_usd`."""
        return compute_cost_usd(model, prompt_tokens, completion_tokens)
