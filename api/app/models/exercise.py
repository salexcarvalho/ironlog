"""IronLog API — Exercise and MuscleGroup models."""

from datetime import datetime

from sqlmodel import Field, SQLModel

from app.core.datetime_utils import utc_now_naive


class MuscleGroupModel(SQLModel, table=True):
    __tablename__ = "muscle_groups"

    id: str = Field(primary_key=True)
    name: str
    color_hex: str = Field(default="#FFFFFF")
    #: `None` = grupo global do catálogo (seed), visível a toda academia e não
    #: editável por ninguém pela API. Preenchido = grupo daquela academia.
    #:
    #: A coluna não existia. A rota de listagem se descrevia como "global +
    #: gym-custom", mas não havia como distinguir: um grupo criado pela
    #: academia A aparecia na lista da B, e a B podia renomeá-lo — inclusive
    #: renomear um grupo global para a plataforma inteira.
    gym_id: str | None = Field(default=None, foreign_key="gyms.id", index=True)


class ExerciseModel(SQLModel, table=True):
    __tablename__ = "exercises"

    id: str = Field(primary_key=True)
    name: str = Field(index=True)
    muscle_group_id: str | None = Field(default=None, foreign_key="muscle_groups.id")
    modality: str = Field(default="strength", index=True)
    tracking_type: str = Field(default="strength")
    description: str | None = Field(default=None)
    image_asset: str | None = Field(default=None)
    is_default: bool = Field(default=True)
    user_id: str | None = None
    gym_id: str | None = Field(default=None, foreign_key="gyms.id", index=True)
    source_exercise_id: str | None = Field(
        default=None,
        foreign_key="exercises.id",
        index=True,
    )
    created_at: datetime = Field(default_factory=utc_now_naive)
