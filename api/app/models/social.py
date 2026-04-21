"""IronLog API — Social feed and community models."""

from datetime import datetime

from sqlmodel import SQLModel, Field

from app.core.datetime_utils import utc_now_naive


class SharedWorkoutModel(SQLModel, table=True):
    __tablename__ = "shared_workouts"

    id: str = Field(primary_key=True)
    user_id: str = Field(foreign_key="users.id", index=True)
    workout_session_id: str = Field(foreign_key="workout_sessions.id", index=True)
    caption: str | None = None
    image_url: str | None = None
    likes_count: int = Field(default=0)
    created_at: datetime = Field(default_factory=utc_now_naive)
    updated_at: datetime = Field(default_factory=utc_now_naive)


class SharedWorkoutLikeModel(SQLModel, table=True):
    __tablename__ = "shared_workout_likes"

    id: str = Field(primary_key=True)
    shared_workout_id: str = Field(foreign_key="shared_workouts.id", index=True)
    user_id: str = Field(foreign_key="users.id", index=True)
    created_at: datetime = Field(default_factory=utc_now_naive)


class UserFollowModel(SQLModel, table=True):
    __tablename__ = "user_follows"

    id: str = Field(primary_key=True)
    follower_user_id: str = Field(foreign_key="users.id", index=True)
    followed_user_id: str = Field(foreign_key="users.id", index=True)
    created_at: datetime = Field(default_factory=utc_now_naive)


class CommunityTemplateModel(SQLModel, table=True):
    __tablename__ = "community_templates"

    id: str = Field(primary_key=True)
    author_user_id: str = Field(foreign_key="users.id", index=True)
    gym_id: str | None = Field(default=None, foreign_key="gyms.id", index=True)
    name: str
    description: str | None = None
    illustration_image: str | None = Field(default=None, max_length=400)
    workouts_count: int = Field(default=1)
    total_exercises: int = Field(default=0)
    uses_count: int = Field(default=0)
    rating: float = Field(default=0.0)
    is_professional: bool = Field(default=False)
    approval_status: str = Field(default="approved", index=True)
    approved_by_user_id: str | None = Field(default=None, foreign_key="users.id")
    approved_at: datetime | None = None
    source: str = Field(default="global", max_length=32, index=True)
    payload_json: str | None = None
    created_at: datetime = Field(default_factory=utc_now_naive)
    updated_at: datetime = Field(default_factory=utc_now_naive)
