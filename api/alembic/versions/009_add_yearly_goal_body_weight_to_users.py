"""Add yearly_goal and body_weight_kg to users

Revision ID: 009_add_yearly_goal_body_weight
Revises: c906a90433c4
Create Date: 2026-04-11 00:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "009_add_yearly_goal_body_weight"
down_revision: Union[str, None] = "c906a90433c4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("users", sa.Column("yearly_goal", sa.Integer(), server_default="0", nullable=False))
    op.add_column("users", sa.Column("body_weight_kg", sa.Float(), nullable=True))


def downgrade() -> None:
    op.drop_column("users", "body_weight_kg")
    op.drop_column("users", "yearly_goal")
