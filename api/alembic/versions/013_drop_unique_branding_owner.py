"""drop unique index on gym_brandings.owner_user_id

A marca é por academia — a chave real é `gym_slug`, que continua única.
Enquanto `owner_user_id` foi único, o dono de duas academias recebia 500
(IntegrityError) ao configurar a marca da segunda, que é o cenário normal de
rede e franquia.

Revision ID: 013_drop_unique_branding_owner
Revises: 012_add_user_streaks
"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "013_drop_unique_branding_owner"
down_revision: str | None = "012_add_user_streaks"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.drop_index("ix_gym_brandings_owner_user_id", table_name="gym_brandings")
    op.create_index("ix_gym_brandings_owner_user_id", "gym_brandings", ["owner_user_id"], unique=False)


def downgrade() -> None:
    # Reverter só funciona se nenhum dono tiver duas marcas.
    op.drop_index("ix_gym_brandings_owner_user_id", table_name="gym_brandings")
    op.create_index("ix_gym_brandings_owner_user_id", "gym_brandings", ["owner_user_id"], unique=True)
