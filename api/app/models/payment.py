"""IronLog API — Cobranças (`API_PLAN.md` §8.5)."""

from datetime import datetime

from sqlalchemy import UniqueConstraint
from sqlmodel import Field, SQLModel

from app.core.datetime_utils import utc_now_naive

#: Métodos que o cliente pede. O provedor sai daqui, não do corpo da
#: requisição: quem cobra escolhe o gateway, quem paga escolhe como pagar.
METODOS = ("pix", "boleto", "card")

#: Roteamento por método. Pix e boleto são domésticos e o Asaas os resolve
#: melhor no Brasil; cartão vai para o Stripe. Trocar o destino de um método é
#: uma linha aqui — nem o app nem o dashboard sabem o nome do gateway.
PROVEDOR_POR_METODO = {"pix": "asaas", "boleto": "asaas", "card": "stripe"}

#: "pending" enquanto o provedor não confirmou. "paid" só pelo webhook —
#: nunca pela resposta do checkout, que só diz que a cobrança foi criada.
STATUS = ("pending", "paid", "failed", "refunded", "canceled")


class InvoiceModel(SQLModel, table=True):
    """Cobrança criada num provedor de pagamento."""

    __tablename__ = "invoices"

    __table_args__ = (
        # O provedor reenvia o mesmo evento quando não recebe 200. Sem esta
        # restrição, uma retentativa criaria uma segunda cobrança para o mesmo
        # pagamento — e o histórico do usuário mostraria a cobrança em dobro.
        UniqueConstraint("provider", "provider_payment_id", name="uq_invoice_provider_payment"),
    )

    id: str = Field(primary_key=True)
    user_id: str = Field(foreign_key="users.id", index=True)
    gym_id: str | None = Field(default=None, foreign_key="gyms.id", index=True)
    provider: str = Field(max_length=20, index=True)
    provider_payment_id: str = Field(max_length=200, index=True)
    method: str = Field(max_length=20)
    amount_cents: int
    currency: str = Field(default="BRL", max_length=3)
    status: str = Field(default="pending", max_length=20, index=True)
    description: str = Field(max_length=300)
    checkout_url: str | None = None
    created_at: datetime = Field(default_factory=utc_now_naive, index=True)
    updated_at: datetime = Field(default_factory=utc_now_naive)
    paid_at: datetime | None = None
