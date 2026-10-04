"""cria social_preferences — a 002 criou a tabela com o nome errado

Revision ID: 018_create_social_preferences
Revises: 017_add_assigned_workouts
Create Date: 2026-09-05

A 002 (`sprint2_social_ranking`) criou `social_preferencess`, com dois esses. O
modelo sempre foi `social_preferences`, então a tabela que a aplicação usa nunca
veio de migration nenhuma — veio do `create_all` do boot. Quem levantasse o
banco só por migration ficava com uma tabela vazia que ninguém lê e sem a que
todo mundo usa.

A tabela errada não é removida aqui: apagar tabela é decisão de quem opera, e
ela está vazia justamente porque a aplicação nunca escreveu nela. Fica
registrada para quem for limpar.

Guardado por inspeção porque todo banco existente já tem a tabela certa, criada
pelo `create_all`.
"""

from collections.abc import Sequence

import sqlalchemy as sa
import sqlmodel

from alembic import op

revision: str = "018_create_social_preferences"
down_revision: str | None = "017_add_assigned_workouts"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if inspector.has_table("social_preferences"):
        return

    op.create_table(
        "social_preferences",
        sa.Column("id", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("user_id", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("gym_id", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("ranking_opt_in", sa.Boolean(), nullable=False),
        sa.Column("share_opt_in", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["gym_id"], ["gyms.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_social_preferences_gym_id", "social_preferences", ["gym_id"], unique=False)
    op.create_index("ix_social_preferences_user_id", "social_preferences", ["user_id"], unique=False)


def downgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if not inspector.has_table("social_preferences"):
        return
    op.drop_index("ix_social_preferences_user_id", table_name="social_preferences")
    op.drop_index("ix_social_preferences_gym_id", table_name="social_preferences")
    op.drop_table("social_preferences")
