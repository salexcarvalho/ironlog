"""add professional_reviews table

`rating_avg` e `rating_count` existiam em `professional_profiles` desde o
começo — servidos ao app, exibidos como estrelas e usados para ordenar a
listagem do marketplace — e nenhum código os escrevia. Todo profissional
aparecia com 0.0 e a ordenação por nota era inerte.

`API_PLAN.md` §8.1 prevê `GET /professionals/:id/reviews`.

Revision ID: 014_add_professional_reviews
Revises: 013_drop_unique_branding_owner
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "014_add_professional_reviews"
down_revision: str | None = "013_drop_unique_branding_owner"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "professional_reviews",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("professional_profile_id", sa.String(), nullable=False),
        sa.Column("client_user_id", sa.String(), nullable=False),
        sa.Column("consultation_id", sa.String(), nullable=True),
        sa.Column("rating", sa.Integer(), nullable=False),
        sa.Column("comment", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.ForeignKeyConstraint(["professional_profile_id"], ["professional_profiles.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["client_user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["consultation_id"], ["consultations.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        # Um cliente avalia um profissional uma vez; reenviar substitui a nota.
        sa.UniqueConstraint("professional_profile_id", "client_user_id", name="uq_review_professional_client"),
    )
    op.create_index(
        "ix_professional_reviews_professional_profile_id", "professional_reviews", ["professional_profile_id"]
    )
    op.create_index("ix_professional_reviews_client_user_id", "professional_reviews", ["client_user_id"])
    op.create_index("ix_professional_reviews_created_at", "professional_reviews", ["created_at"])


def downgrade() -> None:
    op.drop_index("ix_professional_reviews_created_at", table_name="professional_reviews")
    op.drop_index("ix_professional_reviews_client_user_id", table_name="professional_reviews")
    op.drop_index("ix_professional_reviews_professional_profile_id", table_name="professional_reviews")
    op.drop_table("professional_reviews")
