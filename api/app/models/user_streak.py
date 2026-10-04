"""IronLog API — User streak model.

A sequência de treinos vivia só no app (Drift). O `/sync/push` recebia
operações de `streak` — a request de exemplo em `API_PLAN.md` §5.3 as traz —
e as rejeitava com `status: "error"`, porque não havia onde gravar. Sem esta
tabela, quem troca de aparelho perde a sequência.
"""

from datetime import date, datetime

from sqlmodel import Field, SQLModel

from app.core.datetime_utils import utc_now_naive


class UserStreakModel(SQLModel, table=True):
    __tablename__ = "user_streaks"

    id: str = Field(primary_key=True)
    user_id: str = Field(unique=True, foreign_key="users.id")
    current_streak: int = Field(default=0)
    longest_streak: int = Field(default=0)
    last_workout_date: date | None = Field(default=None)
    updated_at: datetime = Field(default_factory=utc_now_naive)
