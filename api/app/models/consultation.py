"""IronLog API — Consultation models for professional services."""

from datetime import datetime

from sqlmodel import Field, SQLModel

from app.core.datetime_utils import utc_now_naive


class ConsultationModel(SQLModel, table=True):
    __tablename__ = "consultations"

    id: str = Field(primary_key=True)
    client_user_id: str = Field(foreign_key="users.id", index=True)
    professional_user_id: str = Field(foreign_key="users.id", index=True)
    professional_profile_id: str = Field(
        foreign_key="professional_profiles.id",
        index=True,
    )

    status: str = Field(default="confirmed", index=True)
    plan: str = Field(default="single_session")
    topic: str | None = None
    scheduled_at: datetime | None = None
    ended_at: datetime | None = None
    last_message_at: datetime | None = Field(default=None, index=True)

    created_at: datetime = Field(default_factory=utc_now_naive)
    updated_at: datetime = Field(default_factory=utc_now_naive)


class ConsultationMessageModel(SQLModel, table=True):
    __tablename__ = "consultation_messages"

    id: str = Field(primary_key=True)
    consultation_id: str = Field(foreign_key="consultations.id", index=True)
    sender_user_id: str = Field(foreign_key="users.id", index=True)
    content: str
    kind: str = Field(default="text")
    created_at: datetime = Field(default_factory=utc_now_naive)
