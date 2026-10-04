"""contratação de consultoria

Revision ID: 023_prof_contracts
Revises: 022_create_invoices
Create Date: 2026-09-06

`API_PLAN.md` §8.1 especifica `POST /professionals/:id/contract`. Ela estava no
inventário de rotas não construídas por depender de duas coisas ausentes: uma
tabela de contrato e a cobrança para amarrar nela. A cobrança chegou em
`022_create_invoices`; esta é a outra metade.

`invoice_id` é o que liga o contrato ao pagamento: o webhook do provedor marca a
fatura como paga e é por esta coluna que ele encontra o contrato a ativar. Sem
ela, o contrato ficaria `pending_payment` para sempre e o cliente pagaria sem
receber acesso.

O id desta revisão é curto de propósito: `alembic_version.version_num` é
`varchar(32)`, e `023_create_professional_contracts` tem 34 caracteres — o
upgrade criava a tabela e morria ao gravar a própria versão, depois de já a ter
criado.
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "023_prof_contracts"
down_revision: str | None = "022_create_invoices"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if "professional_contracts" in set(inspector.get_table_names()):
        return

    op.create_table(
        "professional_contracts",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("professional_profile_id", sa.String(), nullable=False),
        sa.Column("client_user_id", sa.String(), nullable=False),
        sa.Column("plan", sa.String(length=40), nullable=False),
        sa.Column("sessions_included", sa.Integer(), nullable=False),
        sa.Column("amount_cents", sa.Integer(), nullable=False),
        sa.Column("currency", sa.String(length=3), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("invoice_id", sa.String(), nullable=True),
        sa.Column("starts_at", sa.DateTime(), nullable=False),
        sa.Column("ends_at", sa.DateTime(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["professional_profile_id"], ["professional_profiles.id"]),
        sa.ForeignKeyConstraint(["client_user_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["invoice_id"], ["invoices.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_professional_contracts_professional_profile_id",
        "professional_contracts",
        ["professional_profile_id"],
    )
    op.create_index("ix_professional_contracts_client_user_id", "professional_contracts", ["client_user_id"])
    op.create_index("ix_professional_contracts_status", "professional_contracts", ["status"])
    op.create_index("ix_professional_contracts_invoice_id", "professional_contracts", ["invoice_id"])
    op.create_index("ix_professional_contracts_created_at", "professional_contracts", ["created_at"])


def downgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if "professional_contracts" in set(inspector.get_table_names()):
        op.drop_table("professional_contracts")
