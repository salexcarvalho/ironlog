"""IronLog API — User level model."""

from datetime import datetime

from sqlmodel import Field, SQLModel

from app.core.datetime_utils import utc_now_naive


class UserLevelModel(SQLModel, table=True):
    __tablename__ = "user_levels"

    id: str = Field(primary_key=True)
    user_id: str = Field(unique=True, foreign_key="users.id")
    level: int = Field(default=1)
    xp: int = Field(default=0)
    title: str | None = None
    updated_at: datetime = Field(default_factory=utc_now_naive)
