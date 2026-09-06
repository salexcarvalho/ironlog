"""IronLog API — Marketplace models for professional profiles."""

from datetime import datetime

from sqlalchemy import UniqueConstraint
from sqlmodel import Field, SQLModel

from app.core.datetime_utils import utc_now_naive


class ProfessionalProfileModel(SQLModel, table=True):
    __tablename__ = "professional_profiles"

    id: str = Field(primary_key=True)
    user_id: str = Field(foreign_key="users.id", unique=True, index=True)

    display_name: str
    headline: str | None = None
    bio: str | None = None

    specialties_csv: str = Field(default="")
    service_modes_csv: str = Field(default="online")

    city: str | None = Field(default=None, index=True)
    state: str | None = Field(default=None, index=True)

    years_experience: int | None = None
    session_price_brl: float | None = None
    contact_url: str | None = None

    rating_avg: float = Field(default=0.0)
    rating_count: int = Field(default=0)
    is_active: bool = Field(default=True, index=True)

    created_at: datetime = Field(default_factory=utc_now_naive)
    updated_at: datetime = Field(default_factory=utc_now_naive)


class ProfessionalReviewModel(SQLModel, table=True):
    """Avaliação de um cliente sobre um profissional.

    `rating_avg` e `rating_count` existiam em `ProfessionalProfileModel` desde
    o começo — eram servidos ao app, exibidos como estrelas e usados para
    ordenar a listagem do marketplace — e **nenhum código os escrevia**. Todo
    profissional aparecia com 0.0, e a ordenação por nota era inerte.

    `API_PLAN.md` §8.1 prevê `GET /professionals/:id/reviews`; esta tabela é o
    que faltava por trás dele.
    """

    __tablename__ = "professional_reviews"
    __table_args__ = (
        UniqueConstraint("professional_profile_id", "client_user_id", name="uq_review_professional_client"),
    )

    id: str = Field(primary_key=True)
    professional_profile_id: str = Field(foreign_key="professional_profiles.id", index=True)
    # Um cliente avalia um profissional uma vez; editar substitui a nota.
    client_user_id: str = Field(foreign_key="users.id", index=True)
    consultation_id: str | None = Field(default=None, foreign_key="consultations.id")
    rating: int = Field(ge=1, le=5)
    comment: str | None = Field(default=None, max_length=1000)
    created_at: datetime = Field(default_factory=utc_now_naive, index=True)
    updated_at: datetime = Field(default_factory=utc_now_naive)


#: Planos de contratação, em sessões e dias de validade. O preço não está aqui:
#: sai de `session_price_brl`, que o profissional cadastra no próprio perfil —
#: uma tabela de preços fixa no código estaria errada no dia seguinte e não
#: teria como valer para profissionais que cobram diferente.
PLANOS_DE_CONTRATO: dict[str, tuple[int, int]] = {
    # plano: (sessões incluídas, dias de validade)
    "single_session": (1, 30),
    "monthly_consultation": (4, 30),
    "quarterly_consultation": (12, 90),
}

#: `pending_payment` é o estado inicial de todo contrato. Nascer `active`
#: entregaria a consultoria a quem só abriu a tela de pagamento.
STATUS_DE_CONTRATO = ("pending_payment", "active", "canceled", "expired")

#: Estados em que um contrato ainda ocupa a vaga do cliente com aquele
#: profissional — contratar de novo enquanto um deles vale é cobrança dupla.
STATUS_QUE_BLOQUEIAM_NOVO = ("pending_payment", "active")


class ProfessionalContractModel(SQLModel, table=True):
    """Contratação de uma consultoria (`API_PLAN.md` §8.1).

    A rota estava no inventário de não construídas por depender de duas coisas
    que não existiam: uma tabela de contrato e a cobrança para amarrar nela.
    A cobrança chegou com `InvoiceModel`; esta é a outra metade.

    O contrato não guarda cópia do preço do perfil por capricho: `amount_cents`
    é congelado no ato da contratação. Ler o preço do perfil na hora de exibir
    faria um reajuste do profissional reescrever o valor de contratos que já
    foram pagos.
    """

    __tablename__ = "professional_contracts"

    id: str = Field(primary_key=True)
    professional_profile_id: str = Field(foreign_key="professional_profiles.id", index=True)
    client_user_id: str = Field(foreign_key="users.id", index=True)

    plan: str
    sessions_included: int
    amount_cents: int
    currency: str = Field(default="BRL")

    status: str = Field(default="pending_payment", index=True)
    #: A fatura que paga este contrato. É por aqui que o webhook de pagamento
    #: encontra o contrato a ativar.
    invoice_id: str | None = Field(default=None, foreign_key="invoices.id", index=True)

    starts_at: datetime = Field(default_factory=utc_now_naive)
    ends_at: datetime

    created_at: datetime = Field(default_factory=utc_now_naive, index=True)
    updated_at: datetime = Field(default_factory=utc_now_naive)
