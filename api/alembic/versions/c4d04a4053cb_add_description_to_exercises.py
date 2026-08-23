"""add_description_to_exercises

Revision ID: c4d04a4053cb
Revises: 006_hybrid_tpl_ai_consults
Create Date: 2026-04-10 18:30:36.970842

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "c4d04a4053cb"
down_revision: Union[str, None] = "006_hybrid_tpl_ai_consults"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Adicionamos a coluna usando SQL puro com IF NOT EXISTS para evitar erros caso já tenha sido criada manualmente.
    op.execute("ALTER TABLE exercises ADD COLUMN IF NOT EXISTS description TEXT")


def downgrade() -> None:
    op.drop_column("exercises", "description")
