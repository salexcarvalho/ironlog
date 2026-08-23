"""IronLog API — Admin router for dashboard management.

Provides admin endpoints for:
- User management (list, ban, stats)
- Exercise management (CRUD for library)
- System health & metrics
- Achievement management
"""

import hmac
import uuid
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, Response, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_session
from app.core.datetime_utils import utc_now_naive
from app.core.rate_limiter import admin_rate_limit
from app.core.seed_data import DEFAULT_EXERCISE_ASSETS
from app.models.exercise import ExerciseModel, MuscleGroupModel
from app.models.password_reset import PasswordResetToken
from app.models.user import UserModel
from app.models.workout import WorkoutSessionModel

router = APIRouter()

def require_admin_access(
    authorization: str | None = Header(default=None, alias="Authorization"),
) -> None:
    """Verify admin access via Authorization header and configured admin secret."""
    if not settings.admin_secret:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Admin endpoint is not configured",
        )

    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Admin authentication required",
        )

    token = authorization.removeprefix("Bearer ").strip()
    if not token or not hmac.compare_digest(token, settings.admin_secret):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid admin credentials",
        )


# ── Admin: Users ──


@router.get("/admin/users")
@admin_rate_limit
async def admin_list_users(
    request: Request,
    response: Response,
    limit: int = Query(50, le=500),
    offset: int = Query(0),
    search: str | None = None,
    session: AsyncSession = Depends(get_session),
    _: None = Depends(require_admin_access),
):
    """List all registered users (admin only)."""

    query = select(UserModel)

    if search:
        query = query.where(
            (UserModel.name.ilike(f"%{search}%")) |
            (UserModel.email.ilike(f"%{search}%"))
        )

    query = query.order_by(UserModel.created_at.desc()).limit(limit).offset(offset)
    result = await session.execute(query)
    users = result.scalars().all()

    # Get total count
    count_query = select(func.count(UserModel.id))
    if search:
        count_query = count_query.where(
            (UserModel.name.ilike(f"%{search}%")) |
            (UserModel.email.ilike(f"%{search}%"))
        )
    total = (await session.execute(count_query)).scalar()

    return {
        "success": True,
        "data": {
            "users": [
                {
                    "id": u.id,
                    "name": u.name,
                    "email": u.email,
                    "is_premium": u.is_premium,
                    "created_at": u.created_at.isoformat(),
                }
                for u in users
            ],
            "total": total,
            "limit": limit,
            "offset": offset,
        },
    }


@router.get("/admin/users/{user_id}")
@admin_rate_limit
async def admin_get_user(
    request: Request,
    response: Response,
    user_id: str,
    session: AsyncSession = Depends(get_session),
    _: None = Depends(require_admin_access),
):
    """Get detailed user info including stats (admin only)."""

    result = await session.execute(select(UserModel).where(UserModel.id == user_id))
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Get user stats
    workout_count = await session.execute(
        select(func.count(WorkoutSessionModel.id)).where(
            WorkoutSessionModel.user_id == user_id
        )
    )
    total_volume = await session.execute(
        select(func.coalesce(func.sum(WorkoutSessionModel.total_volume_kg), 0)).where(
            WorkoutSessionModel.user_id == user_id
        )
    )

    return {
        "success": True,
        "data": {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "avatar_url": user.avatar_url,
            "weekly_goal": user.weekly_goal,
            "unit_system": user.unit_system,
            "is_premium": user.is_premium,
            "premium_expires_at": user.premium_expires_at.isoformat() if user.premium_expires_at else None,
            "created_at": user.created_at.isoformat(),
            "stats": {
                "total_workouts": workout_count.scalar() or 0,
                "total_volume_kg": total_volume.scalar() or 0.0,
            },
        },
    }


@router.delete("/admin/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
@admin_rate_limit
async def admin_delete_user(
    request: Request,
    response: Response,
    user_id: str,
    session: AsyncSession = Depends(get_session),
    _: None = Depends(require_admin_access),
):
    """Delete a user and all their data (admin only)."""

    # Delete user's workout sessions (cascade)
    await session.execute(
        WorkoutSessionModel.__table__.delete().where(
            WorkoutSessionModel.user_id == user_id
        )
    )

    # Delete user's password reset tokens
    await session.execute(
        PasswordResetToken.__table__.delete().where(
            PasswordResetToken.user_id == user_id
        )
    )

    # Delete user
    result = await session.execute(select(UserModel).where(UserModel.id == user_id))
    user = result.scalar_one_or_none()
    if user:
        await session.delete(user)
        await session.commit()


# ── Admin: Exercises ──


@router.get("/admin/exercises")
@admin_rate_limit
async def admin_list_exercises(
    request: Request,
    response: Response,
    muscle_group: str | None = Query(None),
    modality: str | None = Query(None),
    include_custom: bool = Query(False),
    session: AsyncSession = Depends(get_session),
    _: None = Depends(require_admin_access),
):
    """List all exercises including custom ones (admin only)."""

    query = select(ExerciseModel)
    if not include_custom:
        query = query.where(ExerciseModel.is_default.is_(True))
    if muscle_group:
        query = query.where(ExerciseModel.muscle_group_id == muscle_group)
    if modality:
        query = query.where(ExerciseModel.modality == modality)

    query = query.order_by(ExerciseModel.muscle_group_id, ExerciseModel.name)
    result = await session.execute(query)
    exercises = result.scalars().all()

    return {
        "success": True,
        "data": [
            {
                "id": e.id,
                "name": e.name,
                "muscle_group_id": e.muscle_group_id,
                "modality": e.modality,
                "tracking_type": e.tracking_type,
                "image_asset": e.image_asset,
                "is_default": e.is_default,
                "user_id": e.user_id,
                "created_at": e.created_at.isoformat(),
            }
            for e in exercises
        ],
    }


@router.post("/admin/exercises", status_code=status.HTTP_201_CREATED)
@admin_rate_limit
async def admin_create_exercise(
    request: Request,
    response: Response,
    name: str,
    muscle_group_id: str,
    modality: str = "strength",
    tracking_type: str = "strength",
    image_asset: str | None = None,
    session: AsyncSession = Depends(get_session),
    _: None = Depends(require_admin_access),
):
    """Create a new default exercise (admin only)."""

    exercise_id = f"ex_{uuid.uuid4().hex[:8]}"
    exercise = ExerciseModel(
        id=exercise_id,
        name=name,
        muscle_group_id=muscle_group_id,
        modality=modality,
        tracking_type=tracking_type,
        image_asset=image_asset
        or DEFAULT_EXERCISE_ASSETS.get(
            modality,
            DEFAULT_EXERCISE_ASSETS["strength"],
        ),
        is_default=True,
    )

    session.add(exercise)
    await session.commit()
    await session.refresh(exercise)

    return {
        "success": True,
        "data": {
            "id": exercise.id,
            "name": exercise.name,
            "muscle_group_id": exercise.muscle_group_id,
            "modality": exercise.modality,
            "tracking_type": exercise.tracking_type,
            "image_asset": exercise.image_asset,
        },
    }


@router.delete("/admin/exercises/{exercise_id}", status_code=status.HTTP_204_NO_CONTENT)
@admin_rate_limit
async def admin_delete_exercise(
    request: Request,
    response: Response,
    exercise_id: str,
    session: AsyncSession = Depends(get_session),
    _: None = Depends(require_admin_access),
):
    """Delete an exercise (admin only)."""

    result = await session.execute(
        select(ExerciseModel).where(ExerciseModel.id == exercise_id)
    )
    exercise = result.scalar_one_or_none()

    if not exercise:
        raise HTTPException(status_code=404, detail="Exercise not found")

    await session.delete(exercise)
    await session.commit()


# ── Admin: Muscle Groups ──


@router.get("/admin/muscle-groups")
@admin_rate_limit
async def admin_list_muscle_groups(
    request: Request,
    response: Response,
    session: AsyncSession = Depends(get_session),
    _: None = Depends(require_admin_access),
):
    """List all muscle groups (admin only)."""

    result = await session.execute(select(MuscleGroupModel))
    groups = result.scalars().all()

    return {
        "success": True,
        "data": [
            {"id": g.id, "name": g.name, "color_hex": g.color_hex}
            for g in groups
        ],
    }


# ── Admin: System Metrics ──


@router.get("/admin/metrics")
@admin_rate_limit
async def admin_get_metrics(
    request: Request,
    response: Response,
    session: AsyncSession = Depends(get_session),
    _: None = Depends(require_admin_access),
):
    """Get system-wide metrics (admin only)."""

    # User metrics
    total_users = (await session.execute(select(func.count(UserModel.id)))).scalar()
    premium_users = (await session.execute(
        select(func.count(UserModel.id)).where(UserModel.is_premium.is_(True))
    )).scalar()

    # Workout metrics
    total_sessions = (await session.execute(
        select(func.count(WorkoutSessionModel.id))
    )).scalar()
    total_volume = (await session.execute(
        select(func.coalesce(func.sum(WorkoutSessionModel.total_volume_kg), 0))
    )).scalar()

    # Exercise metrics
    total_exercises = (await session.execute(
        select(func.count(ExerciseModel.id)).where(ExerciseModel.is_default.is_(True))
    )).scalar()
    custom_exercises = (await session.execute(
        select(func.count(ExerciseModel.id)).where(ExerciseModel.is_default.is_(False))
    )).scalar()

    # Recent activity (last 7 days)
    week_ago = utc_now_naive() - timedelta(days=7)
    recent_sessions = (await session.execute(
        select(func.count(WorkoutSessionModel.id)).where(
            WorkoutSessionModel.started_at >= week_ago
        )
    )).scalar()

    return {
        "success": True,
        "data": {
            "users": {
                "total": total_users,
                "premium": premium_users,
                "premium_percentage": round((premium_users / max(total_users, 1)) * 100, 2),
            },
            "workouts": {
                "total_sessions": total_sessions,
                "total_volume_kg": round(total_volume, 2),
                "last_7_days": recent_sessions,
            },
            "exercises": {
                "default": total_exercises,
                "custom": custom_exercises,
            },
            "timestamp": datetime.now(UTC).isoformat(),
        },
    }
