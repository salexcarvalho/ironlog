"""add gym_id to muscle_groups

`muscle_groups` não tinha coluna de academia. A rota de listagem se descrevia
como "global + gym-custom", mas não havia o que distinguisse um do outro: todo
grupo era global de fato.

Reproduzido: a academia A criava um grupo, ele aparecia na lista da academia B,
e a B conseguia renomeá-lo — inclusive renomear um grupo do catálogo de seed
("Peito") para a plataforma inteira, cor e nome.

`SPECS.md` §4.7 trata isolamento por academia como bloqueador de release.

`NULL` fica reservado ao catálogo global, que segue visível a todos e passa a
ser somente leitura pela API. As linhas existentes viram globais — é o que elas
eram na prática, e nenhuma pode ser atribuída retroativamente a uma academia
sem inventar dado.

Revision ID: 015_add_gym_id_to_muscle_groups
Revises: 014_add_professional_reviews
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "015_add_gym_id_to_muscle_groups"
down_revision: str | None = "014_add_professional_reviews"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("muscle_groups", sa.Column("gym_id", sa.String(), nullable=True))
    op.create_index("ix_muscle_groups_gym_id", "muscle_groups", ["gym_id"])
    op.create_foreign_key(
        "fk_muscle_groups_gym_id",
        "muscle_groups",
        "gyms",
        ["gym_id"],
        ["id"],
        ondelete="CASCADE",
    )


def downgrade() -> None:
    op.drop_constraint("fk_muscle_groups_gym_id", "muscle_groups", type_="foreignkey")
    op.drop_index("ix_muscle_groups_gym_id", table_name="muscle_groups")
    op.drop_column("muscle_groups", "gym_id")
