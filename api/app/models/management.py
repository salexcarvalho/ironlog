"""IronLog API — Dashboard management persistence models."""

from datetime import datetime

from sqlmodel import Field, SQLModel

from app.core.datetime_utils import utc_now_naive


class GymSettingsModel(SQLModel, table=True):
    """Tenant-scoped dashboard settings."""

    __tablename__ = "gym_settings"

    id: str = Field(primary_key=True)
    gym_id: str = Field(foreign_key="gyms.id", index=True, unique=True)
    unit_system: str = Field(default="kg", max_length=10)
    language: str = Field(default="pt", max_length=10)
    notifications_enabled: bool = Field(default=True)
    created_at: datetime = Field(default_factory=utc_now_naive)
    updated_at: datetime = Field(default_factory=utc_now_naive)


class GymAchievementModel(SQLModel, table=True):
    """Gym-customizable achievements."""

    __tablename__ = "gym_achievements"

    id: str = Field(primary_key=True)
    gym_id: str = Field(foreign_key="gyms.id", index=True)
    name: str = Field(max_length=200)
    description: str
    xp_reward: int = Field(default=50)
    category: str = Field(default="general", max_length=50, index=True)
    is_active: bool = Field(default=True, index=True)
    created_at: datetime = Field(default_factory=utc_now_naive)
    updated_at: datetime = Field(default_factory=utc_now_naive)


class GymXPRuleModel(SQLModel, table=True):
    """Gym-scoped XP rule configuration."""

    __tablename__ = "gym_xp_rules"

    id: str = Field(primary_key=True)
    gym_id: str = Field(foreign_key="gyms.id", index=True)
    rule_key: str = Field(max_length=100, index=True)
    value: int = Field(default=0)
    created_at: datetime = Field(default_factory=utc_now_naive)
    updated_at: datetime = Field(default_factory=utc_now_naive)

