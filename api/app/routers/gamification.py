"""IronLog API — Gamificação do usuário (sequência e nível).

`API_PLAN.md` §5.6 especifica `GET /gamification/streak` e
`GET /gamification/level`, e nenhum dos dois existia. Só havia as versões sob
`/management/gamification/*`, que são a visão da academia sobre os alunos —
não a do próprio usuário.

Os dados já estavam gravados: `user_streaks` e `user_levels` são populadas pelo
`/sync/push` desde que o caminho de gamificação foi ligado. O que faltava era
o jeito de lê-los sem baixar o perfil inteiro.
"""

from datetime import timedelta

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.datetime_utils import utc_now_naive
from app.core.dependencies import get_current_user
from app.models.user import UserModel
from app.models.user_level import UserLevelModel
from app.models.user_streak import UserStreakModel
from app.models.workout import WorkoutSessionModel

router = APIRouter()


class StreakResponse(BaseModel):
    current_streak: int
    longest_streak: int
    last_workout_date: str | None = None
    weekly_goal: int
    weekly_progress: int


class LevelResponse(BaseModel):
    level: int
    xp: int
    title: str


@router.get("/gamification/streak", response_model=StreakResponse)
async def get_streak(
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Sequência atual do usuário e o andamento da meta da semana."""
    resultado = await session.execute(select(UserStreakModel).where(UserStreakModel.user_id == user.id))
    streak = resultado.scalar_one_or_none()

    # A semana começa na segunda-feira, com a hora zerada — sem isso o corte
    # cairia no instante da consulta e o progresso oscilaria durante o dia.
    agora = utc_now_naive()
    inicio_semana = (agora - timedelta(days=agora.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)

    treinos = await session.execute(
        select(func.count(WorkoutSessionModel.id)).where(
            WorkoutSessionModel.user_id == user.id,
            WorkoutSessionModel.started_at >= inicio_semana,
        )
    )

    return StreakResponse(
        current_streak=streak.current_streak if streak else 0,
        longest_streak=streak.longest_streak if streak else 0,
        last_workout_date=streak.last_workout_date.isoformat() if streak and streak.last_workout_date else None,
        weekly_goal=user.weekly_goal,
        weekly_progress=int(treinos.scalar() or 0),
    )


@router.get("/gamification/level", response_model=LevelResponse)
async def get_level(
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Nível e XP do usuário."""
    resultado = await session.execute(select(UserLevelModel).where(UserLevelModel.user_id == user.id))
    nivel = resultado.scalar_one_or_none()

    return LevelResponse(
        level=nivel.level if nivel else 1,
        xp=nivel.xp if nivel else 0,
        # Conta que ainda não sincronizou começa em "Iniciante", o mesmo
        # rótulo que `/users/me` devolve.
        title=(nivel.title if nivel and nivel.title else "Iniciante"),
    )
