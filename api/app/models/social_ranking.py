"""IronLog API — Social / ranking / moderation models."""

from datetime import datetime
from typing import Optional

from sqlmodel import SQLModel, Field, Relationship

from app.core.datetime_utils import utc_now_naive


class SocialPreferenceModel(SQLModel, table=True):
    """User opt-in preferences for social features per gym."""

    __tablename__ = "social_preferences"

    id: str = Field(primary_key=True)
    user_id: str = Field(..., foreign_key="users.id", index=True)
    gym_id: str = Field(..., foreign_key="gyms.id", index=True)
    ranking_opt_in: bool = Field(default=False)
    share_opt_in: bool = Field(default=False)
    created_at: datetime = Field(default_factory=utc_now_naive)
    updated_at: datetime = Field(default_factory=utc_now_naive)

    class Config:
        unique_in_combination = ["user_id", "gym_id"]


class LeaderboardSnapshotModel(SQLModel, table=True):
    """Snapshot of leaderboard scores per gym per period."""

    __tablename__ = "leaderboard_snapshots"

    id: str = Field(primary_key=True)
    gym_id: str = Field(..., foreign_key="gyms.id", index=True)
    period: str = Field(..., max_length=20, index=True)  # "weekly" | "monthly"
    user_id: str = Field(..., foreign_key="users.id", index=True)
    user_name: str = Field(..., max_length=200)
    score: float = Field(default=0.0)
    position: int = Field(default=0)
    volume_kg: float = Field(default=0.0)
    session_count: int = Field(default=0)
    snapshot_date: datetime = Field(default_factory=utc_now_naive)
    created_at: datetime = Field(default_factory=utc_now_naive)

    class Config:
        unique_in_combination = ["gym_id", "period", "user_id", "snapshot_date"]


class ContentReportModel(SQLModel, table=True):
    """User-generated content report for moderation."""

    __tablename__ = "content_reports"

    id: str = Field(primary_key=True)
    reporter_user_id: str = Field(..., foreign_key="users.id", index=True)
    reported_user_id: str = Field(..., foreign_key="users.id", index=True)
    gym_id: str = Field(..., foreign_key="gyms.id", index=True)
    content_type: str = Field(..., max_length=50)  # "shared_workout" | "community_template" | "profile"
    content_id: str = Field(..., max_length=200)
    reason: str = Field(..., max_length=200)  # "spam" | "inappropriate" | "fake" | "harassment" | "other"
    description: str | None = None
    status: str = Field(default="pending", max_length=20, index=True)  # "pending" | "reviewing" | "resolved" | "dismissed"
    resolution_notes: str | None = None
    resolved_by: str | None = None  # user_id of moderator
    resolved_at: datetime | None = None
    created_at: datetime = Field(default_factory=utc_now_naive)
