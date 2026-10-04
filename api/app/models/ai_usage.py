"""IronLog API — AI usage & cost tracking model.

Uma linha por chamada de LLM, de sucesso ou de falha, conforme
`docs/platform-v2/03-ai-cost-instrumentation.md`.

Regra de PII: esta tabela guarda **somente metadados** (provedor, modelo,
contagem de tokens, custo, latência, status). Prompt e resposta nunca são
persistidos aqui.
"""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import ForeignKey, Index, Numeric, String
from sqlmodel import Column, Field, SQLModel

from app.core.datetime_utils import utc_now_naive


class AIUsageModel(SQLModel, table=True):
    __tablename__ = "ai_usage"
    __table_args__ = (
        Index("ix_ai_usage_tenant_created", "tenant_id", "created_at"),
        Index("ix_ai_usage_user_created", "user_id", "created_at"),
    )

    id: str = Field(primary_key=True)
    # A spec pede FK para tenant, mas /ai/workout-plan/generate não exige
    # X-Gym-Id — um usuário sem academia gera plano igual. Deixar nulo
    # registra a chamada mesmo sem tenant, em vez de perder a linha.
    # Sem index=True: `ix_ai_usage_tenant_created` já cobre a busca só por
    # tenant pelo prefixo à esquerda, e um índice a mais aqui divergiria da
    # migration 011 — schema de teste e de produção têm de ser o mesmo.
    tenant_id: str | None = Field(
        default=None,
        sa_column=Column(String, ForeignKey("gyms.id", ondelete="SET NULL"), nullable=True),
    )
    user_id: str | None = Field(
        default=None,
        sa_column=Column(String, ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
    )
    request_id: str = Field(index=True)
    provider: str  # 'openrouter' | 'openai'
    model: str
    prompt_tokens: int = Field(default=0)
    completion_tokens: int = Field(default=0)
    total_tokens: int = Field(default=0)
    cost_usd: Decimal = Field(default=Decimal("0"), sa_column=Column(Numeric(10, 6), nullable=False))
    latency_ms: int = Field(default=0)
    status: str  # 'success' | 'error' | 'fallback'
    error_code: str | None = Field(default=None)
    created_at: datetime = Field(default_factory=utc_now_naive, index=True)
