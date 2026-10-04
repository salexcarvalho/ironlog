"""IronLog API — Marketplace models for professional profiles."""

from datetime import datetime

from sqlmodel import Field, SQLModel

from app.core.datetime_utils import utc_now_naive


class ProfessionalProfileModel(SQLModel, table=True):
    __tablename__ = "professional_profiles"

    id: str = Field(primary_key=True)
    user_id: str = Field(foreign_key="users.id", unique=True, index=True)

    display_name: str
    headline: str | None = None
    bio: str | None = None

    specialties_csv: str = Field(default="")
    service_modes_csv: str = Field(default="online")

    city: str | None = Field(default=None, index=True)
    state: str | None = Field(default=None, index=True)

    years_experience: int | None = None
    session_price_brl: float | None = None
    contact_url: str | None = None

    rating_avg: float = Field(default=0.0)
    rating_count: int = Field(default=0)
    is_active: bool = Field(default=True, index=True)

    created_at: datetime = Field(default_factory=utc_now_naive)
    updated_at: datetime = Field(default_factory=utc_now_naive)
