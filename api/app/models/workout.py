"""IronLog API — Sync log and workout session models for cloud sync."""

from datetime import datetime
from sqlmodel import SQLModel, Field
from typing import Optional

from app.core.datetime_utils import utc_now_naive


class WorkoutSessionModel(SQLModel, table=True):
    __tablename__ = "workout_sessions"

    id: str = Field(primary_key=True)
    user_id: str = Field(foreign_key="users.id", index=True)
    template_id: str | None = None
    name: str
    started_at: datetime
    finished_at: datetime | None = None
    duration_minutes: int | None = None
    total_volume_kg: float = Field(default=0.0)
    notes: str | None = None
    is_synced: bool = Field(default=False)
    created_at: datetime = Field(default_factory=utc_now_naive)
    updated_at: datetime = Field(default_factory=utc_now_naive)


class WorkoutSessionExerciseModel(SQLModel, table=True):
    __tablename__ = "workout_session_exercises"

    id: str = Field(primary_key=True)
    session_id: str = Field(foreign_key="workout_sessions.id", index=True)
    exercise_id: str = Field(foreign_key="exercises.id")
    weight_kg: float | None = None
    reps: int | None = None
    sets: int | None = None
    order_index: int
    notes: str | None = None
    is_completed: bool = Field(default=True)


class SyncLogModel(SQLModel, table=True):
    """Tracks pending sync operations for conflict resolution."""
    __tablename__ = "sync_log"

    id: str = Field(primary_key=True)
    user_id: str = Field(foreign_key="users.id", index=True)
    entity_type: str  # workout_session, workout_template, streak, etc.
    entity_id: str
    action: str  # create, update, delete
    local_id: str
    payload: str  # JSON
    is_synced: bool = Field(default=False)
    created_at: datetime = Field(default_factory=utc_now_naive)


class WorkoutTemplateModel(SQLModel, table=True):
    """Reusable workout template."""
    __tablename__ = "workout_templates"

    id: str = Field(primary_key=True)
    user_id: str | None = Field(None, foreign_key="users.id", index=True)
    name: str
    description: str | None = None
    category: str = Field(default="Hipertrofia", max_length=40, index=True)
    intensity: str = Field(default="Intermediário", max_length=20, index=True)
    illustration_image: str | None = Field(default=None, max_length=400)
    is_public: bool = Field(default=False)
    use_count: int = Field(default=0)
    created_at: datetime = Field(default_factory=utc_now_naive)
    updated_at: datetime = Field(default_factory=utc_now_naive)


class WorkoutTemplateExerciseModel(SQLModel, table=True):
    """Exercise within a workout template."""
    __tablename__ = "workout_template_exercises"

    id: str = Field(primary_key=True)
    template_id: str = Field(foreign_key="workout_templates.id", index=True)
    exercise_id: str = Field(foreign_key="exercises.id")
    order_index: int
    default_weight: float | None = None
    default_reps: int | None = None
    default_sets: int | None = None
