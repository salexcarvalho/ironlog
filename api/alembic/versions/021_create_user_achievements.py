"""conquistas desbloqueadas por usuário

Revision ID: 021_create_user_achievements
Revises: 020_create_gym_challenges
Create Date: 2026-09-06

`SyncOperation.entity` já aceitava `"achievement"` e `SyncPullResponse` já tinha
o campo `achievements`, mas não havia tabela: o push respondia
`status: "error"` para essa entidade e o pull devolvia lista vazia fixa.
Conquista desbloqueada no aparelho não subia, e aparelho novo não recebia
nenhuma. `API_PLAN.md` §5.6 especifica `GET /gamification/achievements`, que
também dependia disto.
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "021_create_user_achievements"
down_revision: str | None = "020_create_gym_challenges"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if "user_achievements" in set(inspector.get_table_names()):
        return

    op.create_table(
        "user_achievements",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("user_id", sa.String(), nullable=False),
        sa.Column("achievement_id", sa.String(), nullable=False),
        sa.Column("gym_id", sa.String(), nullable=False),
        sa.Column("unlocked_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["achievement_id"], ["gym_achievements.id"]),
        sa.ForeignKeyConstraint(["gym_id"], ["gyms.id"]),
        sa.PrimaryKeyConstraint("id"),
        # Desbloquear duas vezes contaria a conquista duas vezes no
        # `unlock_count` da tela de gestão.
        sa.UniqueConstraint("user_id", "achievement_id", name="uq_user_achievement"),
    )
    op.create_index("ix_user_achievements_user_id", "user_achievements", ["user_id"])
    op.create_index("ix_user_achievements_achievement_id", "user_achievements", ["achievement_id"])
    op.create_index("ix_user_achievements_gym_id", "user_achievements", ["gym_id"])


def downgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if "user_achievements" in set(inspector.get_table_names()):
        op.drop_table("user_achievements")
