"""Management router — gyms overview."""

import uuid
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.dependencies import get_current_user
from app.core.logger import logger
from app.core.tenant import (
    TenantContext,
    require_overview_read,
)
from app.models.gym import GymMembershipModel, GymModel
from app.models.user import UserModel
from app.models.workout import (
    WorkoutSessionModel,
)
from app.routers.management.schemas import EnhancedOverviewResponse, GymListResponse, GymResponse, VolumeDataPoint

router = APIRouter()


# ── Gym Endpoints ──


@router.get("/management/gyms", response_model=GymListResponse)
async def list_user_gyms(
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """List all gyms the current user has access to."""
    if user.is_superuser:
        result = await session.execute(select(GymModel).where(GymModel.status == "active").order_by(GymModel.name))
        gym_rows = result.scalars().all()
        gyms = [GymResponse(id=gym.id, name=gym.name, slug=gym.slug, status=gym.status) for gym in gym_rows]
    else:
        result = await session.execute(
            select(GymMembershipModel, GymModel)
            .join(GymModel, GymMembershipModel.gym_id == GymModel.id)
            .where(GymMembershipModel.user_id == user.id)
            .where(GymMembershipModel.is_active == True)
            .where(GymModel.status == "active")
            .order_by(GymModel.name)
        )
        rows = result.all()
        gyms = [GymResponse(id=gym.id, name=gym.name, slug=gym.slug, status=gym.status) for _, gym in rows]
    return {"gyms": gyms}


@router.post("/management/gyms", response_model=GymResponse)
async def create_gym(
    name: str = Query(..., min_length=2, max_length=200),
    slug: str = Query(..., min_length=2, max_length=100),
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Create a new gym and assign the creator as owner."""
    existing = await session.execute(select(GymModel).where(GymModel.slug == slug))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail=f"Slug '{slug}' is already taken")

    gym = GymModel(
        id=f"gym_{uuid.uuid4().hex[:12]}",
        name=name,
        slug=slug,
    )
    session.add(gym)

    membership = GymMembershipModel(
        id=f"gm_{uuid.uuid4().hex[:12]}",
        user_id=user.id,
        gym_id=gym.id,
        role="owner",
    )
    session.add(membership)

    await session.commit()
    await session.refresh(gym)

    logger.info("Gym created: %s (%s) by user %s", gym.name, gym.slug, user.id)

    return GymResponse(id=gym.id, name=gym.name, slug=gym.slug, status=gym.status)


# ── Enhanced Overview (S2) ──


@router.get("/management/overview", response_model=EnhancedOverviewResponse)
async def get_overview(
    tenant_ctx: TenantContext = Depends(require_overview_read),
    session: AsyncSession = Depends(get_session),
):
    """Get enhanced dashboard overview with chart data for the current gym."""
    now = datetime.utcnow()
    week_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    week_start = week_start.replace(day=now.day - now.weekday())  # Monday
    month_start = week_start.replace(day=1)

    # Total and active members
    members_result = await session.execute(
        select(
            func.count(GymMembershipModel.id),
            func.count(GymMembershipModel.id).filter(GymMembershipModel.is_active == True),
        ).where(GymMembershipModel.gym_id == tenant_ctx.gym_id)
    )
    total_members, active_members = members_result.one()

    # Workouts this week/month
    base_workout_query = (
        select(func.count(WorkoutSessionModel.id))
        .join(UserModel, WorkoutSessionModel.user_id == UserModel.id)
        .join(GymMembershipModel, UserModel.id == GymMembershipModel.user_id)
        .where(GymMembershipModel.gym_id == tenant_ctx.gym_id)
    )

    workouts_week_result = await session.execute(base_workout_query.where(WorkoutSessionModel.started_at >= week_start))
    workouts_week = workouts_week_result.scalar() or 0

    workouts_month_result = await session.execute(
        base_workout_query.where(WorkoutSessionModel.started_at >= month_start)
    )
    workouts_month = workouts_month_result.scalar() or 0

    # No-show rate
    active_with_workout = await session.execute(
        select(func.count(func.distinct(WorkoutSessionModel.user_id)))
        .join(UserModel, WorkoutSessionModel.user_id == UserModel.id)
        .join(GymMembershipModel, UserModel.id == GymMembershipModel.user_id)
        .where(GymMembershipModel.gym_id == tenant_ctx.gym_id)
        .where(GymMembershipModel.is_active == True)
        .where(WorkoutSessionModel.started_at >= week_start)
    )
    active_with_workout_count = active_with_workout.scalar() or 0
    no_show_rate = 1.0 - (active_with_workout_count / max(active_members, 1))

    # S2: Weekly volume chart data (last 7 days)
    seven_days_ago = now - timedelta(days=7)
    volume_result = await session.execute(
        select(
            func.date(WorkoutSessionModel.started_at).label("workout_date"),
            func.sum(WorkoutSessionModel.total_volume_kg).label("total_volume"),
            func.count(WorkoutSessionModel.id).label("session_count"),
        )
        .join(UserModel, WorkoutSessionModel.user_id == UserModel.id)
        .join(GymMembershipModel, UserModel.id == GymMembershipModel.user_id)
        .where(GymMembershipModel.gym_id == tenant_ctx.gym_id)
        .where(WorkoutSessionModel.started_at >= seven_days_ago)
        .group_by(func.date(WorkoutSessionModel.started_at))
        .order_by(func.date(WorkoutSessionModel.started_at))
    )
    volume_rows = volume_result.all()

    # Fill gaps with zero days
    volume_map = {str(row.workout_date): row for row in volume_rows}
    weekly_volume: list[VolumeDataPoint] = []
    for i in range(7, 0, -1):
        day = (now - timedelta(days=i - 1)).date()
        row = volume_map.get(str(day))
        weekly_volume.append(
            VolumeDataPoint(
                date=str(day),
                total_volume_kg=round(float(row.total_volume), 1) if row else 0.0,
                session_count=row.session_count if row else 0,
            )
        )

    # S2: Top exercises this week (by frequency)
    top_exercises_result = await session.execute(
        select(
            func.count(WorkoutSessionModel.id).label("count"),
        )
        .join(UserModel, WorkoutSessionModel.user_id == UserModel.id)
        .join(GymMembershipModel, UserModel.id == GymMembershipModel.user_id)
        .where(GymMembershipModel.gym_id == tenant_ctx.gym_id)
        .where(WorkoutSessionModel.started_at >= week_start)
    )
    top_exercises_count = top_exercises_result.scalar() or 0

    top_exercises = [
        {"label": "Total Sessions", "value": top_exercises_count},
    ]

    return EnhancedOverviewResponse(
        gym=GymResponse(
            id=tenant_ctx.gym.id,
            name=tenant_ctx.gym.name,
            slug=tenant_ctx.gym.slug,
            status=tenant_ctx.gym.status,
        ),
        total_members=total_members,
        active_members=active_members,
        total_workouts_this_week=workouts_week,
        total_workouts_this_month=workouts_month,
        no_show_rate=round(no_show_rate, 3),
        weekly_volume=weekly_volume,
        top_exercises=top_exercises,
        timestamp=now.isoformat(),
    )
