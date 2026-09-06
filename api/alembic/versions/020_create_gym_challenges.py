"""desafios de academia e inscrições

Revision ID: 020_create_gym_challenges
Revises: 019_unique_social_preferences
Create Date: 2026-09-06

O `API_PLAN.md` §7.4 especifica três rotas de desafio em três linhas, sem
schema. Nenhuma foi construída — mas a tela de gamificação do dashboard foi, e
chamava `GET`, `POST` e `PATCH /management/gamification/challenges`, que davam
404 em produção. O contrato das colunas vem de lá.

`challenge_participants` guarda só a inscrição. O progresso é contado das
sessões de treino dentro do período do desafio, na hora da leitura: um contador
gravado teria que ser mantido em sincronia a cada treino, sincronização,
correção e exclusão, e o número certo já está no histórico.
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "020_create_gym_challenges"
down_revision: str | None = "019_unique_social_preferences"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    existentes = set(inspector.get_table_names())

    if "gym_challenges" not in existentes:
        op.create_table(
            "gym_challenges",
            sa.Column("id", sa.String(), nullable=False),
            sa.Column("gym_id", sa.String(), nullable=False),
            sa.Column("title", sa.String(length=200), nullable=False),
            sa.Column("description", sa.String(), nullable=False),
            sa.Column("type", sa.String(length=20), nullable=False),
            sa.Column("target", sa.Integer(), nullable=False),
            sa.Column("xp_bonus", sa.Integer(), nullable=False),
            sa.Column("start_date", sa.DateTime(), nullable=False),
            sa.Column("end_date", sa.DateTime(), nullable=False),
            sa.Column("is_active", sa.Boolean(), nullable=False),
            sa.Column("created_at", sa.DateTime(), nullable=False),
            sa.Column("updated_at", sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(["gym_id"], ["gyms.id"]),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_gym_challenges_gym_id", "gym_challenges", ["gym_id"])
        op.create_index("ix_gym_challenges_type", "gym_challenges", ["type"])
        op.create_index("ix_gym_challenges_is_active", "gym_challenges", ["is_active"])
        op.create_index("ix_gym_challenges_start_date", "gym_challenges", ["start_date"])
        op.create_index("ix_gym_challenges_end_date", "gym_challenges", ["end_date"])

    if "challenge_participants" not in existentes:
        op.create_table(
            "challenge_participants",
            sa.Column("id", sa.String(), nullable=False),
            sa.Column("challenge_id", sa.String(), nullable=False),
            sa.Column("user_id", sa.String(), nullable=False),
            sa.Column("joined_at", sa.DateTime(), nullable=False),
            sa.ForeignKeyConstraint(["challenge_id"], ["gym_challenges.id"]),
            sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
            sa.PrimaryKeyConstraint("id"),
            # Entrar duas vezes no mesmo desafio contaria a pessoa duas vezes no
            # `participant_count` e a colocaria duas vezes no leaderboard.
            sa.UniqueConstraint("challenge_id", "user_id", name="uq_challenge_participant"),
        )
        op.create_index("ix_challenge_participants_challenge_id", "challenge_participants", ["challenge_id"])
        op.create_index("ix_challenge_participants_user_id", "challenge_participants", ["user_id"])


def downgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    existentes = set(inspector.get_table_names())
    if "challenge_participants" in existentes:
        op.drop_table("challenge_participants")
    if "gym_challenges" in existentes:
        op.drop_table("gym_challenges")
