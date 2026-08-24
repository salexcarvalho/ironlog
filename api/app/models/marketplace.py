"""IronLog API — Marketplace models for professional profiles."""

from datetime import datetime

from sqlalchemy import UniqueConstraint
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


class ProfessionalReviewModel(SQLModel, table=True):
    """Avaliação de um cliente sobre um profissional.

    `rating_avg` e `rating_count` existiam em `ProfessionalProfileModel` desde
    o começo — eram servidos ao app, exibidos como estrelas e usados para
    ordenar a listagem do marketplace — e **nenhum código os escrevia**. Todo
    profissional aparecia com 0.0, e a ordenação por nota era inerte.

    `API_PLAN.md` §8.1 prevê `GET /professionals/:id/reviews`; esta tabela é o
    que faltava por trás dele.
    """

    __tablename__ = "professional_reviews"
    __table_args__ = (
        UniqueConstraint("professional_profile_id", "client_user_id", name="uq_review_professional_client"),
    )

    id: str = Field(primary_key=True)
    professional_profile_id: str = Field(foreign_key="professional_profiles.id", index=True)
    # Um cliente avalia um profissional uma vez; editar substitui a nota.
    client_user_id: str = Field(foreign_key="users.id", index=True)
    consultation_id: str | None = Field(default=None, foreign_key="consultations.id")
    rating: int = Field(ge=1, le=5)
    comment: str | None = Field(default=None, max_length=1000)
    created_at: datetime = Field(default_factory=utc_now_naive, index=True)
    updated_at: datetime = Field(default_factory=utc_now_naive)
