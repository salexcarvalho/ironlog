"""IronLog API — Dashboard management persistence models."""

from datetime import datetime

from sqlalchemy import UniqueConstraint
from sqlmodel import Field, SQLModel

from app.core.datetime_utils import utc_now_naive


class GymSettingsModel(SQLModel, table=True):
    """Tenant-scoped dashboard settings."""

    __tablename__ = "gym_settings"

    id: str = Field(primary_key=True)
    gym_id: str = Field(foreign_key="gyms.id", index=True, unique=True)
    unit_system: str = Field(default="kg", max_length=10)
    language: str = Field(default="pt", max_length=10)
    notifications_enabled: bool = Field(default=True)
    created_at: datetime = Field(default_factory=utc_now_naive)
    updated_at: datetime = Field(default_factory=utc_now_naive)


class GymAchievementModel(SQLModel, table=True):
    """Gym-customizable achievements."""

    __tablename__ = "gym_achievements"

    id: str = Field(primary_key=True)
    gym_id: str = Field(foreign_key="gyms.id", index=True)
    name: str = Field(max_length=200)
    description: str
    xp_reward: int = Field(default=50)
    category: str = Field(default="general", max_length=50, index=True)
    is_active: bool = Field(default=True, index=True)
    created_at: datetime = Field(default_factory=utc_now_naive)
    updated_at: datetime = Field(default_factory=utc_now_naive)


class GymXPRuleModel(SQLModel, table=True):
    """Gym-scoped XP rule configuration."""

    __tablename__ = "gym_xp_rules"

    id: str = Field(primary_key=True)
    gym_id: str = Field(foreign_key="gyms.id", index=True)
    rule_key: str = Field(max_length=100, index=True)
    value: int = Field(default=0)
    created_at: datetime = Field(default_factory=utc_now_naive)
    updated_at: datetime = Field(default_factory=utc_now_naive)


class GymChallengeModel(SQLModel, table=True):
    """Desafio de academia — meta com prazo e bônus de XP.

    O `API_PLAN.md` especifica desafios em três linhas, sem schema. O contrato
    aqui vem do dashboard, que já tinha a tela pronta chamando três rotas que
    não existiam: `title`, `description`, `type`, `target`, `xp_bonus`,
    `start_date`, `end_date`, `is_active` e a contagem de participantes.
    """

    __tablename__ = "gym_challenges"

    id: str = Field(primary_key=True)
    gym_id: str = Field(foreign_key="gyms.id", index=True)
    title: str = Field(max_length=200)
    description: str
    # "weekly" | "monthly" | "custom" — os três que o dashboard oferece.
    type: str = Field(default="weekly", max_length=20, index=True)
    #: Quantos treinos concluídos no período fecham o desafio.
    target: int = Field(default=5)
    xp_bonus: int = Field(default=200)
    start_date: datetime = Field(default_factory=utc_now_naive, index=True)
    end_date: datetime = Field(default_factory=utc_now_naive, index=True)
    is_active: bool = Field(default=True, index=True)
    created_at: datetime = Field(default_factory=utc_now_naive)
    updated_at: datetime = Field(default_factory=utc_now_naive)


class ChallengeParticipantModel(SQLModel, table=True):
    """Inscrição de um usuário num desafio.

    O progresso não é gravado aqui: é contado das sessões de treino dentro do
    período do desafio, na hora da leitura. Guardar um contador exigiria manter
    os dois em sincronia a cada treino, sincronização, correção e exclusão — e
    o número certo já está no histórico.
    """

    __tablename__ = "challenge_participants"

    __table_args__ = (UniqueConstraint("challenge_id", "user_id", name="uq_challenge_participant"),)

    id: str = Field(primary_key=True)
    challenge_id: str = Field(foreign_key="gym_challenges.id", index=True)
    user_id: str = Field(foreign_key="users.id", index=True)
    joined_at: datetime = Field(default_factory=utc_now_naive)


class UserAchievementModel(SQLModel, table=True):
    """Conquista desbloqueada por um usuário.

    Faltava onde gravar. `SyncOperation.entity` já aceitava `"achievement"` e
    `SyncPullResponse` já tinha o campo `achievements`, mas o push respondia
    `status: "error"` para essa entidade e o pull devolvia lista vazia fixa:
    conquista desbloqueada no aparelho não subia, e aparelho novo não recebia
    nenhuma.

    `gym_id` fica gravado junto porque a conquista é da academia
    (`gym_achievements`), e a mesma pessoa pode treinar em mais de uma.
    """

    __tablename__ = "user_achievements"

    __table_args__ = (UniqueConstraint("user_id", "achievement_id", name="uq_user_achievement"),)

    id: str = Field(primary_key=True)
    user_id: str = Field(foreign_key="users.id", index=True)
    achievement_id: str = Field(foreign_key="gym_achievements.id", index=True)
    gym_id: str = Field(foreign_key="gyms.id", index=True)
    unlocked_at: datetime = Field(default_factory=utc_now_naive)
