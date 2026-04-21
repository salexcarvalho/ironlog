"""IronLog API — Sync schemas."""

from pydantic import BaseModel, Field
from typing import Literal


# ── Request Schemas ──


class SyncOperation(BaseModel):
    """A single sync operation from the client."""
    type: Literal["create", "update", "delete"]
    entity: Literal["workout_session", "workout_template", "streak", "achievement", "exercise"]
    id: str  # Local UUID
    data: dict
    local_timestamp: str


class SyncPushRequest(BaseModel):
    """Push local changes to cloud."""
    operations: list[SyncOperation]
    last_sync_at: str | None = None


class SyncResolveRequest(BaseModel):
    """Resolve a sync conflict."""
    entity: str
    id: str
    resolution: Literal["local", "server", "custom"]
    custom_data: dict | None = None


# ── Response Schemas ──


class SyncedItem(BaseModel):
    local_id: str
    server_id: str
    status: Literal["ok", "conflict", "error"]


class SyncConflict(BaseModel):
    entity: str
    id: str
    local_data: dict
    server_data: dict
    local_timestamp: str
    server_timestamp: str


class SyncPushResponse(BaseModel):
    success: bool = True
    synced: list[SyncedItem] = []
    conflicts: list[SyncConflict] = []
    server_timestamp: str


class WorkoutSessionSync(BaseModel):
    id: str
    name: str
    started_at: str
    finished_at: str | None = None
    duration_minutes: int | None = None
    total_volume_kg: float = 0
    exercises: list[dict] = []
    updated_at: str


class AchievementSync(BaseModel):
    achievement_id: str
    unlocked_at: str


class SyncPullResponse(BaseModel):
    success: bool = True
    user_profile: dict | None = None
    workout_sessions: list[WorkoutSessionSync] = []
    workout_templates: list[dict] = []
    achievements: list[AchievementSync] = []
    streak: dict | None = None
    level: dict | None = None
    has_more: bool = False
    server_timestamp: str


class SyncResolveResponse(BaseModel):
    success: bool = True
    resolved_id: str
    resolution: str
