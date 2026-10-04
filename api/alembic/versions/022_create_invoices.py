"""cobranças de pagamento

Revision ID: 022_create_invoices
Revises: 021_create_user_achievements
Create Date: 2026-09-06

`API_PLAN.md` §8.5 especifica `POST /payments/checkout-session`,
`POST /payments/webhook` e `GET /payments/invoices`. Nenhuma existia, e o motivo
registrado no inventário era a escolha do provedor: `webhook` não se escreve sem
saber o formato e a assinatura de quem chama.

Escolhidos dois, roteados pelo método: Pix e boleto no Asaas, cartão no Stripe.

A unicidade em (provider, provider_payment_id) é o que impede cobrança dupla: o
provedor reenvia o mesmo evento quando não recebe 200, e sem ela a retentativa
criaria uma segunda linha para o mesmo pagamento.
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "022_create_invoices"
down_revision: str | None = "021_create_user_achievements"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if "invoices" in set(inspector.get_table_names()):
        return

    op.create_table(
        "invoices",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("user_id", sa.String(), nullable=False),
        sa.Column("gym_id", sa.String(), nullable=True),
        sa.Column("provider", sa.String(length=20), nullable=False),
        sa.Column("provider_payment_id", sa.String(length=200), nullable=False),
        sa.Column("method", sa.String(length=20), nullable=False),
        sa.Column("amount_cents", sa.Integer(), nullable=False),
        sa.Column("currency", sa.String(length=3), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("description", sa.String(length=300), nullable=False),
        sa.Column("checkout_url", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.Column("paid_at", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["gym_id"], ["gyms.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("provider", "provider_payment_id", name="uq_invoice_provider_payment"),
    )
    op.create_index("ix_invoices_user_id", "invoices", ["user_id"])
    op.create_index("ix_invoices_gym_id", "invoices", ["gym_id"])
    op.create_index("ix_invoices_provider", "invoices", ["provider"])
    op.create_index("ix_invoices_provider_payment_id", "invoices", ["provider_payment_id"])
    op.create_index("ix_invoices_status", "invoices", ["status"])
    op.create_index("ix_invoices_created_at", "invoices", ["created_at"])


def downgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if "invoices" in set(inspector.get_table_names()):
        op.drop_table("invoices")
