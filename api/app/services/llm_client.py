"""LLM client — chamada HTTP, instrumentação de uso e custo.

Implementa a PR 3.1 de ``docs/platform-v2/03-ai-cost-instrumentation.md``:
toda chamada a provedor de LLM passa por aqui, que captura o bloco ``usage``
da resposta, aplica a tabela :data:`MODEL_PRICING` e devolve um
:class:`AIUsageRecord` para o chamador persistir em ``ai_usage``.

Vale para ``openrouter`` e ``openai``, e o registro sai tanto no caminho de
sucesso quanto no de erro — sem isso, uma queda de provedor sumiria da
contabilidade justamente quando ela importa.

Regra de PII: não logar nem persistir prompt/resposta por este wrapper.
Só metadados (modelo, contagem de tokens, custo, latência, status).
"""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Final

import httpx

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


class LlmProviderError(RuntimeError):
    """Falha ao chamar o provedor, já com o registro de uso anexado.

    O registro vem junto para o chamador conseguir gravar a linha de erro em
    ``ai_usage`` antes de propagar — a spec exige uma linha por chamada,
    inclusive nas que falharam.
    """

    def __init__(self, message: str, record: AIUsageRecord) -> None:
        super().__init__(message)
        self.record = record


class LlmClient:
    """Dono de todo o tráfego HTTP para provedores de LLM."""

    #: Endpoint da OpenAI. O da OpenRouter vem de `settings.openrouter_base_url`.
    OPENAI_URL: Final[str] = "https://api.openai.com/v1/chat/completions"

    def __init__(self, *, http_client: httpx.AsyncClient | None = None, timeout: float = 45.0) -> None:
        self._http = http_client
        self._timeout = timeout

    @staticmethod
    def cost(model: str, prompt_tokens: int, completion_tokens: int) -> Decimal:
        """Reexporta :func:`compute_cost_usd` por conveniência."""
        return compute_cost_usd(model, prompt_tokens, completion_tokens)

    # ── Chamada ──

    async def complete(
        self,
        *,
        provider: str,
        model: str,
        prompt: str,
        system_prompt: str,
        tenant_id: str | None = None,
        user_id: str | None = None,
        request_id: str | None = None,
        status: str = "success",
        temperature: float = 0.4,
    ) -> tuple[str, AIUsageRecord]:
        """Chama o provedor e devolve ``(conteúdo, registro de uso)``.

        `status` é o rótulo aplicado ao registro quando a chamada dá certo —
        o chamador passa ``"fallback"`` na segunda tentativa para a linha
        gravada distinguir uma resposta do provedor primário de uma do
        reserva.

        Levanta :class:`LlmProviderError` (com o registro dentro) em qualquer
        falha, para o chamador gravar a linha de erro.
        """
        record_id = request_id or str(uuid.uuid4())
        started = time.perf_counter()

        def _record(
            *,
            usage: dict[str, Any] | None,
            call_status: str,
            error_code: str | None = None,
        ) -> AIUsageRecord:
            usage = usage or {}
            prompt_tokens = int(usage.get("prompt_tokens") or 0)
            completion_tokens = int(usage.get("completion_tokens") or 0)
            # `total_tokens` do provedor manda; a soma é só o fallback quando
            # ele não vem (alguns modelos da OpenRouter omitem o campo).
            total_tokens = int(usage.get("total_tokens") or (prompt_tokens + completion_tokens))
            return AIUsageRecord(
                request_id=record_id,
                tenant_id=tenant_id,
                user_id=user_id,
                provider=provider,
                model=model,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                total_tokens=total_tokens,
                cost_usd=compute_cost_usd(model, prompt_tokens, completion_tokens),
                latency_ms=int((time.perf_counter() - started) * 1000),
                status=call_status,
                error_code=error_code,
            )

        try:
            url, payload, headers = self._build_request(provider, model, prompt, system_prompt, temperature)
        except Exception as exc:
            raise LlmProviderError(
                str(exc), _record(usage=None, call_status="error", error_code="not_configured")
            ) from exc

        try:
            body = await self._post(url, payload, headers)
        except httpx.HTTPStatusError as exc:
            code = f"http_{exc.response.status_code}"
            raise LlmProviderError(str(exc), _record(usage=None, call_status="error", error_code=code)) from exc
        except Exception as exc:
            code = type(exc).__name__
            raise LlmProviderError(str(exc), _record(usage=None, call_status="error", error_code=code)) from exc

        content = body.get("choices", [{}])[0].get("message", {}).get("content", "")
        # O uso é contabilizado mesmo quando o conteúdo vem vazio: o provedor
        # cobrou os tokens de qualquer jeito.
        return content, _record(usage=body.get("usage"), call_status=status)

    # ── Interno ──

    def _build_request(
        self,
        provider: str,
        model: str,
        prompt: str,
        system_prompt: str,
        temperature: float,
    ) -> tuple[str, dict[str, Any], dict[str, str]]:
        from app.core.config import settings

        payload: dict[str, Any] = {
            "model": model,
            "temperature": temperature,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt},
            ],
        }

        if provider == "openai":
            api_key = (settings.openai_api_key or "").strip()
            if not api_key:
                raise RuntimeError("OPENAI_API_KEY is not configured")
            return (
                self.OPENAI_URL,
                payload,
                {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            )

        api_key = (settings.openrouter_api_key or "").strip()
        if not api_key:
            raise RuntimeError("OPENROUTER_API_KEY is not configured")
        return (
            settings.openrouter_base_url,
            payload,
            {
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
                "HTTP-Referer": "https://ironlog.app",
                "X-Title": "IronLog",
            },
        )

    async def _post(self, url: str, payload: dict[str, Any], headers: dict[str, str]) -> dict[str, Any]:
        if self._http is not None:
            response = await self._http.post(url, json=payload, headers=headers)
            response.raise_for_status()
            return response.json()

        async with httpx.AsyncClient(timeout=self._timeout) as client:
            response = await client.post(url, json=payload, headers=headers)
        response.raise_for_status()
        return response.json()
