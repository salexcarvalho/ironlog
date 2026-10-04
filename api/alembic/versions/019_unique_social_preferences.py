"""unicidade de social_preferences por usuário e academia

Revision ID: 019_unique_social_preferences
Revises: 018_create_social_preferences
Create Date: 2026-09-06

O modelo declarava a unicidade com `class Config: unique_in_combination`, chave
que não existe no SQLModel nem no Pydantic e era ignorada em silêncio. Em
`permissions` e `leaderboard_snapshots` a restrição existia mesmo assim, porque
as migrations 001 e 002 a criavam — o modelo é que estava mudo.

Em `social_preferences` não existia em lugar nenhum: a 002 criou a tabela com o
nome errado (`social_preferencess`) e a 018 criou a certa a partir do modelo,
que não declarava nada. Sem isto, a mesma pessoa pode ter duas linhas de
preferência na mesma academia, e qual delas vale passa a depender da ordem da
consulta.

Guardado por inspeção: quem já tiver a restrição não a cria de novo.
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "019_unique_social_preferences"
down_revision: str | None = "018_create_social_preferences"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Em Postgres o nome de restrição é único no schema inteiro, e
# `uq_social_prefs_user_gym` já pertence à `social_preferencess` que a 002 criou
# com o nome errado. Daí o nome próprio aqui.
NOME = "uq_social_preferences_user_gym"


def _tem_restricao(inspector: sa.Inspector) -> bool:
    return any(u.get("name") == NOME for u in inspector.get_unique_constraints("social_preferences"))


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if not inspector.has_table("social_preferences") or _tem_restricao(inspector):
        return

    # Linha duplicada impediria a criação. Mantém a mais recente de cada par,
    # que é a que a aplicação estaria lendo hoje por ordem de atualização.
    op.execute(
        sa.text(
            """
            DELETE FROM social_preferences
            WHERE id NOT IN (
                SELECT id FROM (
                    SELECT id,
                           ROW_NUMBER() OVER (
                               PARTITION BY user_id, gym_id ORDER BY updated_at DESC, id DESC
                           ) AS posicao
                    FROM social_preferences
                ) AS ranqueadas
                WHERE posicao = 1
            )
            """
        )
    )
    op.create_unique_constraint(NOME, "social_preferences", ["user_id", "gym_id"])


def downgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if inspector.has_table("social_preferences") and _tem_restricao(inspector):
        op.drop_constraint(NOME, "social_preferences", type_="unique")
