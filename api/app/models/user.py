"""IronLog API — SQLAlchemy models."""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlmodel import Field, SQLModel

from app.core.datetime_utils import utc_now_naive

if TYPE_CHECKING:
    pass  # Future: from .user_level import UserLevelModel

# ── Base model ──


class TimestampMixin(SQLModel):
    """Mixin for created_at / updated_at timestamps."""

    created_at: datetime = Field(default_factory=utc_now_naive)
    updated_at: datetime = Field(default_factory=utc_now_naive)


# ── User ──


class UserModel(SQLModel, table=True):
    __tablename__ = "users"

    id: str = Field(primary_key=True)
    name: str
    email: str = Field(unique=True, index=True)
    password_hash: str
    avatar_url: str | None = None
    weekly_goal: int = Field(default=4)
    unit_system: str = Field(default="kg")
    is_premium: bool = Field(default=False)
    premium_expires_at: datetime | None = None
    yearly_goal: int = Field(default=0)
    body_weight_kg: float | None = None
    is_superuser: bool = Field(default=False)
    device_id: str | None = None
    created_at: datetime = Field(default_factory=utc_now_naive)
    updated_at: datetime = Field(default_factory=utc_now_naive)
