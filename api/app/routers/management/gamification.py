"""Management router — gamification."""

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.errors import not_found_error
from app.core.tenant import (
    TenantContext,
    require_members_write,
    require_overview_read,
)
from app.models.gym import GymMembershipModel
from app.models.management import GymAchievementModel, GymXPRuleModel
from app.models.user_level import UserLevelModel

router = APIRouter()


# S9: GAMIFICATION
# =============================================================================


class AchievementResponse(BaseModel):
    id: str
    name: str
    description: str
    xp_reward: int
    category: str
    is_active: bool
    unlock_count: int


class AchievementUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    xp_reward: int | None = None
    category: str | None = None
    is_active: bool | None = None


class AchievementCreate(BaseModel):
    name: str
    description: str
    xp_reward: int = 50
    category: str = "general"


class GamificationOverview(BaseModel):
    total_users: int
    avg_level: float
    avg_streak: float
    total_achievements_unlocked: int


class XPRule(BaseModel):
    rule: str
    value: int


class XPRuleUpdate(BaseModel):
    rules: list[XPRule]


class LevelRule(BaseModel):
    level: int
    min_xp: int
    title: str


DEFAULT_XP_RULES: dict[str, int] = {
    "workout_completed": 50,
    "workout_45_min_bonus": 10,
    "workout_60_min_bonus": 25,
    "streak_7_days_bonus": 100,
    "streak_30_days_bonus": 500,
}


@router.get("/management/gamification/overview", response_model=GamificationOverview)
async def get_gamification_overview(
    tenant_ctx: TenantContext = Depends(require_overview_read),
    session: AsyncSession = Depends(get_session),
):
    """Get gamification stats for the gym."""
    # Users in this gym
    user_count_result = await session.execute(
        select(func.count())
        .select_from(GymMembershipModel)
        .where(GymMembershipModel.gym_id == tenant_ctx.gym_id)
        .where(GymMembershipModel.is_active == True)
    )
    total_users = user_count_result.scalar() or 0

    # Average level
    avg_level_result = await session.execute(
        select(func.avg(UserLevelModel.level))
        .join(GymMembershipModel, UserLevelModel.user_id == GymMembershipModel.user_id)
        .where(GymMembershipModel.gym_id == tenant_ctx.gym_id)
    )
    avg_level = round(avg_level_result.scalar() or 1, 1)

    achievements_result = await session.execute(
        select(func.count())
        .select_from(GymAchievementModel)
        .where(GymAchievementModel.gym_id == tenant_ctx.gym_id)
        .where(GymAchievementModel.is_active == True)
    )

    return GamificationOverview(
        total_users=total_users,
        avg_level=avg_level,
        avg_streak=0.0,  # Streaks are per-user, aggregate later
        total_achievements_unlocked=achievements_result.scalar() or 0,
    )


@router.get("/management/gamification/achievements", response_model=list[AchievementResponse])
async def list_achievements(
    tenant_ctx: TenantContext = Depends(require_overview_read),
    session: AsyncSession = Depends(get_session),
):
    """List gym achievements."""
    result = await session.execute(
        select(GymAchievementModel)
        .where(GymAchievementModel.gym_id == tenant_ctx.gym_id)
        .order_by(GymAchievementModel.created_at.desc())
    )
    rows = result.scalars().all()
    return [
        AchievementResponse(
            id=a.id,
            name=a.name,
            description=a.description,
            xp_reward=a.xp_reward,
            category=a.category,
            is_active=a.is_active,
            unlock_count=0,
        )
        for a in rows
    ]


@router.post("/management/gamification/achievements", response_model=AchievementResponse)
async def create_achievement(
    body: AchievementCreate,
    tenant_ctx: TenantContext = Depends(require_members_write),
    session: AsyncSession = Depends(get_session),
):
    """Create achievement in current gym."""
    row = GymAchievementModel(
        id=f"ach_{uuid.uuid4().hex[:10]}",
        gym_id=tenant_ctx.gym_id,
        name=body.name,
        description=body.description,
        xp_reward=body.xp_reward,
        category=body.category,
        is_active=True,
    )
    session.add(row)
    await session.commit()
    await session.refresh(row)

    return AchievementResponse(
        id=row.id,
        name=row.name,
        description=row.description,
        xp_reward=row.xp_reward,
        category=row.category,
        is_active=row.is_active,
        unlock_count=0,
    )


@router.patch("/management/gamification/achievements/{achievement_id}", response_model=AchievementResponse)
async def update_achievement(
    achievement_id: str,
    body: AchievementUpdate,
    tenant_ctx: TenantContext = Depends(require_members_write),
    session: AsyncSession = Depends(get_session),
):
    """Update achievement in current gym."""
    result = await session.execute(
        select(GymAchievementModel).where(
            and_(
                GymAchievementModel.id == achievement_id,
                GymAchievementModel.gym_id == tenant_ctx.gym_id,
            )
        )
    )
    row = result.scalar_one_or_none()
    if not row:
        raise not_found_error("Achievement")

    if body.name is not None:
        row.name = body.name
    if body.description is not None:
        row.description = body.description
    if body.xp_reward is not None:
        row.xp_reward = body.xp_reward
    if body.category is not None:
        row.category = body.category
    if body.is_active is not None:
        row.is_active = body.is_active
    row.updated_at = datetime.utcnow()

    await session.commit()
    await session.refresh(row)
    return AchievementResponse(
        id=row.id,
        name=row.name,
        description=row.description,
        xp_reward=row.xp_reward,
        category=row.category,
        is_active=row.is_active,
        unlock_count=0,
    )


@router.get("/management/gamification/xp-rules", response_model=list[XPRule])
async def list_xp_rules(
    tenant_ctx: TenantContext = Depends(require_overview_read),
    session: AsyncSession = Depends(get_session),
):
    """List gym XP rules with defaults fallback."""
    result = await session.execute(select(GymXPRuleModel).where(GymXPRuleModel.gym_id == tenant_ctx.gym_id))
    rows = result.scalars().all()
    values = dict(DEFAULT_XP_RULES)
    for row in rows:
        values[row.rule_key] = row.value
    return [XPRule(rule=k, value=v) for k, v in values.items()]


@router.patch("/management/gamification/xp-rules", response_model=list[XPRule])
async def update_xp_rules(
    body: XPRuleUpdate,
    tenant_ctx: TenantContext = Depends(require_members_write),
    session: AsyncSession = Depends(get_session),
):
    """Upsert gym XP rules."""
    existing_result = await session.execute(select(GymXPRuleModel).where(GymXPRuleModel.gym_id == tenant_ctx.gym_id))
    existing_rows = {row.rule_key: row for row in existing_result.scalars().all()}
    seen_keys: set[str] = set()

    for rule in body.rules:
        seen_keys.add(rule.rule)
        existing = existing_rows.get(rule.rule)
        if existing:
            existing.value = rule.value
            existing.updated_at = datetime.utcnow()
        else:
            session.add(
                GymXPRuleModel(
                    id=f"xpr_{uuid.uuid4().hex[:10]}",
                    gym_id=tenant_ctx.gym_id,
                    rule_key=rule.rule,
                    value=rule.value,
                )
            )

    await session.commit()
    return await list_xp_rules(tenant_ctx, session)


@router.get("/management/gamification/levels", response_model=list[LevelRule])
async def list_gamification_levels(
    tenant_ctx: TenantContext = Depends(require_overview_read),
    session: AsyncSession = Depends(get_session),
):
    """Return level thresholds used by the app."""
    return [
        LevelRule(level=1, min_xp=0, title="Iniciante"),
        LevelRule(level=5, min_xp=500, title="Consistente"),
        LevelRule(level=10, min_xp=1500, title="Intermediário"),
        LevelRule(level=20, min_xp=4000, title="Avançado"),
        LevelRule(level=30, min_xp=8000, title="Elite"),
    ]


# =============================================================================
