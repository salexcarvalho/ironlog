"""IronLog API — User profile schemas."""

from pydantic import BaseModel, Field


class UserStatsResponse(BaseModel):
    total_workouts: int
    current_streak: int
    longest_streak: int
    level: int
    xp: int
    level_title: str


class UserProfileResponse(BaseModel):
    id: str
    name: str
    email: str
    avatar_url: str | None = None
    weekly_goal: int
    unit_system: str
    is_premium: bool
    premium_expires_at: str | None = None
    yearly_goal: int = 0
    body_weight_kg: float | None = None
    stats: UserStatsResponse
    created_at: str


class UpdateProfileRequest(BaseModel):
    name: str | None = Field(None, min_length=2, max_length=100)
    weekly_goal: int | None = Field(None, ge=3, le=7)
    unit_system: str | None = None
    yearly_goal: int | None = Field(None, ge=0)
    body_weight_kg: float | None = Field(None, gt=0)
