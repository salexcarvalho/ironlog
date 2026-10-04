"""Management router — schemas."""

from pydantic import BaseModel

# ── Pydantic Schemas ──


class GymResponse(BaseModel):
    id: str
    name: str
    slug: str
    status: str


class GymListResponse(BaseModel):
    gyms: list[GymResponse]


class MemberResponse(BaseModel):
    id: str
    user_id: str
    user_name: str
    email: str | None
    role: str
    is_active: bool
    total_workouts: int = 0
    last_workout_at: str | None = None
    created_at: str


class MemberUpdateRequest(BaseModel):
    role: str | None = None
    is_active: bool | None = None


class MemberListResponse(BaseModel):
    members: list[MemberResponse]
    total: int
    page: int = 1
    page_size: int = 20
    total_pages: int = 1


# S2: Volume data point for weekly chart
class VolumeDataPoint(BaseModel):
    date: str
    total_volume_kg: float
    session_count: int


# S2: Enhanced overview response
class EnhancedOverviewResponse(BaseModel):
    gym: GymResponse
    total_members: int
    active_members: int
    total_workouts_this_week: int
    total_workouts_this_month: int
    no_show_rate: float
    weekly_volume: list[VolumeDataPoint]
    top_exercises: list[dict]
    timestamp: str


# S3: Social preferences
class SocialPreferenceResponse(BaseModel):
    user_id: str
    gym_id: str
    ranking_opt_in: bool
    share_opt_in: bool
    updated_at: str


class SocialPreferenceUpdate(BaseModel):
    ranking_opt_in: bool | None = None
    share_opt_in: bool | None = None


# S3: Leaderboard entry
class LeaderboardEntry(BaseModel):
    position: int
    user_id: str
    user_name: str
    score: float
    volume_kg: float
    session_count: int


class LeaderboardResponse(BaseModel):
    gym_id: str
    period: str
    scope: str = "gym"
    entries: list[LeaderboardEntry]
    generated_at: str


# S3: Content report
class ContentReportCreate(BaseModel):
    reported_user_id: str
    content_type: str
    content_id: str
    reason: str
    description: str | None = None


class ContentReportResponse(BaseModel):
    id: str
    reporter_user_id: str
    reported_user_id: str
    gym_id: str
    content_type: str
    reason: str
    description: str | None
    status: str
    created_at: str


class ContentReportListItem(BaseModel):
    id: str
    reported_user_name: str
    reporter_user_name: str
    content_type: str
    reason: str
    status: str
    created_at: str


class ModerationReportList(BaseModel):
    reports: list[ContentReportListItem]
    total: int
    pending_count: int


class ResolveReportRequest(BaseModel):
    action: str  # "resolved" | "dismissed"
    notes: str | None = None
