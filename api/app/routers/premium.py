"""IronLog API — Premium and Analytics router.

Provides endpoints for:
- Premium subscription status
- RevenueCat webhook
- Advanced analytics (summary, heatmap, 1RM)
"""

import hashlib
import hmac
import json
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import is_local_env, settings
from app.core.database import get_session
from app.core.dependencies import get_current_user, require_premium
from app.models.exercise import ExerciseModel
from app.models.user import UserModel
from app.models.workout import WorkoutSessionExerciseModel, WorkoutSessionModel

router = APIRouter()


def _period_start(period: str) -> datetime:
    now = datetime.now(UTC).replace(tzinfo=None)
    if period == "30d":
        return now - timedelta(days=30)
    if period == "90d":
        return now - timedelta(days=90)
    if period == "1y":
        return now - timedelta(days=365)
    return datetime(2000, 1, 1)


def _parse_ms_epoch(value: object) -> datetime | None:
    if value is None:
        return None
    try:
        ms = int(value)
    except (TypeError, ValueError):
        return None
    return datetime.fromtimestamp(ms / 1000, tz=UTC).replace(tzinfo=None)


def _estimate_1rm(weight_kg: float, reps: int) -> float:
    if reps <= 0:
        return weight_kg
    return weight_kg * (1 + (reps / 30))


# ── Premium Endpoints ──


@router.get("/premium/status")
async def get_premium_status(user: UserModel = Depends(get_current_user)):
    """Check premium subscription status."""
    return {
        "success": True,
        "data": {
            "is_premium": user.is_premium,
            "premium_expires_at": user.premium_expires_at.isoformat() if user.premium_expires_at else None,
        },
    }


@router.post("/premium/webhook/revenuecat")
async def revenuecat_webhook(
    request: Request,
    session: AsyncSession = Depends(get_session),
    x_revenuecat_signature: str | None = Header(
        default=None,
        alias="X-RevenueCat-Signature",
    ),
):
    """Webhook endpoint for RevenueCat events.

    Handles:
    - INITIAL_PURCHASE
    - RENEWAL
    - CANCELLATION
    - EXPIRATION
    """
    raw_body = await request.body()

    # Sem segredo configurado, este endpoint não tinha autenticação nenhuma: um
    # POST anônimo com `{"event": {"type": "INITIAL_PURCHASE", "app_user_id":
    # "<id de qualquer um>", "expiration_at_ms": <futuro distante>}}` ligava
    # premium vitalício para qualquer conta. O default de
    # `revenuecat_webhook_secret` é `None`, e nada exigia a variável.
    if not settings.revenuecat_webhook_secret:
        if not is_local_env(settings.app_env):
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="RevenueCat webhook is not configured on server",
            )
    else:
        if not x_revenuecat_signature:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Missing RevenueCat signature",
            )
        expected = hmac.new(
            settings.revenuecat_webhook_secret.encode("utf-8"),
            raw_body,
            hashlib.sha256,
        ).hexdigest()
        if not hmac.compare_digest(expected, x_revenuecat_signature):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid RevenueCat signature",
            )

    try:
        payload = json.loads(raw_body.decode("utf-8") or "{}")
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        # Corpo inválido é erro de quem chamou, não 500 nosso.
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid RevenueCat payload",
        ) from exc
    if not isinstance(payload, dict):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid RevenueCat payload",
        )
    event = payload.get("event", {})
    event_type = str(event.get("type", "")).upper()
    user_id = event.get("app_user_id") or event.get("user_id")

    if not user_id:
        return {
            "success": True,
            "message": "Ignored event without user id",
        }

    result = await session.execute(select(UserModel).where(UserModel.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        return {
            "success": True,
            "message": f"Ignored event {event_type} for unknown user",
        }

    expires_at = _parse_ms_epoch(event.get("expiration_at_ms")) or _parse_ms_epoch(event.get("expires_date_ms"))
    if expires_at is not None:
        user.premium_expires_at = expires_at

    premium_enable_events = {
        "INITIAL_PURCHASE",
        "RENEWAL",
        "UNCANCELLATION",
        "NON_RENEWING_PURCHASE",
        "PRODUCT_CHANGE",
    }

    if event_type in premium_enable_events:
        user.is_premium = True
    elif event_type == "EXPIRATION":
        user.is_premium = False
    elif event_type == "CANCELLATION":
        # Cancellation can keep access until expiration date.
        if user.premium_expires_at and user.premium_expires_at > datetime.now(UTC).replace(tzinfo=None):
            user.is_premium = True
        else:
            user.is_premium = False

    await session.commit()

    return {
        "success": True,
        "message": f"Processed {event_type} event",
        "data": {
            "user_id": user.id,
            "is_premium": user.is_premium,
            "premium_expires_at": user.premium_expires_at.isoformat() if user.premium_expires_at else None,
        },
    }


# ── Analytics Endpoints ──


@router.get("/analytics/summary")
async def get_analytics_summary(
    period: str = Query("30d", pattern="^(30d|90d|1y|all)$"),
    premium_user: UserModel = Depends(require_premium),
    session: AsyncSession = Depends(get_session),
):
    """Get workout summary with advanced stats."""
    from_date = _period_start(period)

    # Get session stats
    result = await session.execute(
        select(
            func.count(WorkoutSessionModel.id),
            func.coalesce(func.sum(WorkoutSessionModel.total_volume_kg), 0),
            func.coalesce(func.avg(WorkoutSessionModel.duration_minutes), 0),
        ).where(
            WorkoutSessionModel.user_id == premium_user.id,
            WorkoutSessionModel.started_at >= from_date,
        )
    )
    total_workouts, total_volume, avg_duration = result.one()

    # Get most trained muscle group
    muscle_group_result = await session.execute(
        select(ExerciseModel.muscle_group_id, func.count(WorkoutSessionExerciseModel.id))
        .join(WorkoutSessionExerciseModel, ExerciseModel.id == WorkoutSessionExerciseModel.exercise_id)
        .join(WorkoutSessionModel, WorkoutSessionExerciseModel.session_id == WorkoutSessionModel.id)
        .where(
            WorkoutSessionModel.user_id == premium_user.id,
            WorkoutSessionModel.started_at >= from_date,
            ExerciseModel.muscle_group_id.isnot(None),
        )
        .group_by(ExerciseModel.muscle_group_id)
        .order_by(func.count(WorkoutSessionExerciseModel.id).desc())
        .limit(1)
    )
    most_trained_mg = muscle_group_result.first()

    return {
        "success": True,
        "data": {
            "period": period,
            "total_workouts": total_workouts,
            "total_volume_kg": round(total_volume, 2),
            "avg_duration_minutes": round(avg_duration, 1) if avg_duration else 0,
            "most_trained_muscle_group": most_trained_mg[0] if most_trained_mg else None,
        },
    }


@router.get("/analytics/exercise/{exercise_id}/progress")
async def get_exercise_progress(
    exercise_id: str,
    period: str = Query("90d", pattern="^(30d|90d|1y|all)$"),
    premium_user: UserModel = Depends(require_premium),
    session: AsyncSession = Depends(get_session),
):
    """Get exercise progress data with 1RM estimation."""
    from_date = _period_start(period)

    # Get exercise name
    exercise_result = await session.execute(select(ExerciseModel.name).where(ExerciseModel.id == exercise_id))
    exercise_name = exercise_result.scalar() or "Unknown Exercise"

    # Get exercise sessions
    sessions_result = await session.execute(
        select(
            WorkoutSessionModel.started_at,
            WorkoutSessionExerciseModel.weight_kg,
            WorkoutSessionExerciseModel.reps,
            WorkoutSessionExerciseModel.sets,
        )
        .join(WorkoutSessionExerciseModel, WorkoutSessionModel.id == WorkoutSessionExerciseModel.session_id)
        .where(
            WorkoutSessionModel.user_id == premium_user.id,
            WorkoutSessionExerciseModel.exercise_id == exercise_id,
            WorkoutSessionModel.started_at >= from_date,
            WorkoutSessionExerciseModel.weight_kg.isnot(None),
        )
        .order_by(WorkoutSessionModel.started_at)
    )
    rows = sessions_result.all()

    data_points = []
    max_weight = 0

    for row in rows:
        weight = row.weight_kg or 0
        reps = row.reps or 0
        sets = row.sets or 0
        volume = weight * reps * sets

        if weight > max_weight:
            max_weight = weight

        data_points.append(
            {
                "date": row.started_at.isoformat(),
                "weight_kg": weight,
                "reps": reps,
                "sets": sets,
                "volume_kg": volume,
            }
        )

    # 1RM estimation using Epley formula: 1RM = weight * (1 + reps/30)
    def estimate_1rm(weight, reps):
        if reps == 0:
            return weight
        return round(weight * (1 + reps / 30), 1)

    # Get latest entry for current 1RM
    current_1rm = 0
    max_1rm = 0
    if data_points:
        last = data_points[-1]
        current_1rm = estimate_1rm(last["weight_kg"], last["reps"])

        for dp in data_points:
            rm = estimate_1rm(dp["weight_kg"], dp["reps"])
            if rm > max_1rm:
                max_1rm = rm

    return {
        "success": True,
        "data": {
            "exercise_id": exercise_id,
            "exercise_name": exercise_name,
            "period": period,
            "data_points": data_points,
            "progression": {
                "start_weight": data_points[0]["weight_kg"] if data_points else 0,
                "current_weight": data_points[-1]["weight_kg"] if data_points else 0,
                "max_weight": max_weight,
                "progress_percentage": round(
                    ((data_points[-1]["weight_kg"] - data_points[0]["weight_kg"]) / max(data_points[0]["weight_kg"], 1))
                    * 100,
                    1,
                )
                if data_points
                else 0,
            },
            "estimated_1rm": {
                "current": current_1rm,
                "max_in_period": max_1rm,
            },
        },
    }


@router.get("/analytics/heatmap")
async def get_workout_heatmap(
    year: int = Query(None),
    premium_user: UserModel = Depends(require_premium),
    session: AsyncSession = Depends(get_session),
):
    """Get workout frequency heatmap data."""
    from datetime import datetime

    now = datetime.now(UTC)
    target_year = year or now.year

    # Get all sessions for the year
    from datetime import date

    year_start = date(target_year, 1, 1)
    year_end = date(target_year, 12, 31)

    result = await session.execute(
        select(
            func.date(WorkoutSessionModel.started_at),
            func.count(WorkoutSessionModel.id),
        )
        .where(
            WorkoutSessionModel.user_id == premium_user.id,
            WorkoutSessionModel.started_at >= year_start,
            WorkoutSessionModel.started_at <= year_end,
        )
        .group_by(func.date(WorkoutSessionModel.started_at))
    )
    rows = result.all()

    days = {str(row[0]): row[1] for row in rows}

    return {
        "success": True,
        "data": {
            "year": target_year,
            "days": days,
        },
    }


@router.get("/analytics/weekly-volume")
async def get_weekly_volume(
    weeks: int = Query(12, ge=1, le=52),
    premium_user: UserModel = Depends(require_premium),
    session: AsyncSession = Depends(get_session),
):
    """Get weekly volume breakdown."""
    now = datetime.now(UTC).replace(tzinfo=None)
    from_date = now - timedelta(weeks=weeks)

    dialect = session.get_bind().dialect.name if session.get_bind() is not None else ""
    if dialect == "sqlite":
        week_expr = func.strftime("%Y-%W", WorkoutSessionModel.started_at)
    else:
        # PostgreSQL (and compatible): ISO week key.
        week_expr = func.to_char(
            func.date_trunc("week", WorkoutSessionModel.started_at),
            "IYYY-IW",
        )

    result = await session.execute(
        select(
            week_expr,
            func.coalesce(func.sum(WorkoutSessionModel.total_volume_kg), 0),
            func.count(WorkoutSessionModel.id),
        )
        .where(
            WorkoutSessionModel.user_id == premium_user.id,
            WorkoutSessionModel.started_at >= from_date,
        )
        .group_by(week_expr)
        .order_by(week_expr)
    )
    rows = result.all()

    weekly_data = []
    for row in rows:
        weekly_data.append(
            {
                "week": row[0],
                "volume_kg": round(row[1], 2),
                "workouts": row[2],
            }
        )

    return {
        "success": True,
        "data": {
            "weeks": weeks,
            "weekly_data": weekly_data,
        },
    }


@router.get("/analytics/muscle-group-distribution")
async def get_muscle_group_distribution(
    period: str = Query("30d", pattern="^(30d|90d|1y|all)$"),
    premium_user: UserModel = Depends(require_premium),
    session: AsyncSession = Depends(get_session),
):
    """Get muscle group training distribution."""
    from_date = _period_start(period)

    result = await session.execute(
        select(
            ExerciseModel.muscle_group_id,
            func.count(WorkoutSessionExerciseModel.id),
            func.coalesce(
                func.sum(
                    WorkoutSessionExerciseModel.weight_kg
                    * WorkoutSessionExerciseModel.reps
                    * WorkoutSessionExerciseModel.sets
                ),
                0,
            ),
        )
        .join(WorkoutSessionExerciseModel, ExerciseModel.id == WorkoutSessionExerciseModel.exercise_id)
        .join(WorkoutSessionModel, WorkoutSessionExerciseModel.session_id == WorkoutSessionModel.id)
        .where(
            WorkoutSessionModel.user_id == premium_user.id,
            WorkoutSessionModel.started_at >= from_date,
            ExerciseModel.muscle_group_id.isnot(None),
        )
        .group_by(ExerciseModel.muscle_group_id)
        .order_by(func.count(WorkoutSessionExerciseModel.id).desc())
    )
    rows = result.all()

    distribution = []
    for row in rows:
        distribution.append(
            {
                "muscle_group_id": row[0],
                "exercise_count": row[1],
                "total_volume_kg": round(row[2], 2),
            }
        )

    return {
        "success": True,
        "data": {
            "period": period,
            "distribution": distribution,
        },
    }


@router.get("/analytics/plateau-detection")
async def get_plateau_detection(
    period_days: int = Query(42, ge=14, le=180),
    min_points: int = Query(4, ge=3, le=12),
    min_improvement_pct: float = Query(3.0, ge=0.5, le=15.0),
    premium_user: UserModel = Depends(require_premium),
    session: AsyncSession = Depends(get_session),
):
    """Detect potential strength plateaus per exercise.

    A plateau is flagged when the best estimated 1RM of recent sets
    fails to improve by at least `min_improvement_pct` versus baseline
    while training volume remains roughly comparable.
    """
    now = datetime.now(UTC).replace(tzinfo=None)
    from_date = now - timedelta(days=period_days)

    rows_result = await session.execute(
        select(
            ExerciseModel.id,
            ExerciseModel.name,
            WorkoutSessionModel.started_at,
            WorkoutSessionExerciseModel.weight_kg,
            WorkoutSessionExerciseModel.reps,
            WorkoutSessionExerciseModel.sets,
        )
        .join(
            WorkoutSessionExerciseModel,
            ExerciseModel.id == WorkoutSessionExerciseModel.exercise_id,
        )
        .join(
            WorkoutSessionModel,
            WorkoutSessionExerciseModel.session_id == WorkoutSessionModel.id,
        )
        .where(
            WorkoutSessionModel.user_id == premium_user.id,
            WorkoutSessionModel.started_at >= from_date,
            ExerciseModel.modality == "strength",
            WorkoutSessionExerciseModel.weight_kg.isnot(None),
            WorkoutSessionExerciseModel.reps.isnot(None),
        )
        .order_by(ExerciseModel.id, WorkoutSessionModel.started_at)
    )
    rows = rows_result.all()

    grouped: dict[str, dict] = {}
    for row in rows:
        weight = float(row.weight_kg or 0.0)
        reps = int(row.reps or 0)
        sets = int(row.sets or 1)
        if weight <= 0 or reps <= 0:
            continue

        if row.id not in grouped:
            grouped[row.id] = {
                "exercise_name": row.name,
                "samples": [],
            }

        grouped[row.id]["samples"].append(
            {
                "date": row.started_at,
                "estimated_1rm": _estimate_1rm(weight, reps),
                "volume": weight * reps * max(sets, 1),
            }
        )

    threshold = float(min_improvement_pct)
    detections = []

    for exercise_id, payload in grouped.items():
        samples = payload["samples"]
        if len(samples) < min_points:
            continue

        split_index = max(1, len(samples) - 2)
        baseline_samples = samples[:split_index]
        recent_samples = samples[split_index:]
        if not baseline_samples or not recent_samples:
            continue

        baseline_best = max(s["estimated_1rm"] for s in baseline_samples)
        recent_best = max(s["estimated_1rm"] for s in recent_samples)

        baseline_avg_volume = sum(s["volume"] for s in baseline_samples) / len(baseline_samples)
        recent_avg_volume = sum(s["volume"] for s in recent_samples) / len(recent_samples)

        improvement_pct = ((recent_best - baseline_best) / max(baseline_best, 1.0)) * 100.0
        volume_change_pct = ((recent_avg_volume - baseline_avg_volume) / max(baseline_avg_volume, 1.0)) * 100.0

        volume_is_comparable = recent_avg_volume >= (baseline_avg_volume * 0.85)
        is_plateau = improvement_pct < threshold and volume_is_comparable
        if not is_plateau:
            continue

        relative_gap = max(0.0, threshold - improvement_pct) / threshold
        risk_score = min(
            100,
            max(
                1,
                int(round((relative_gap * 80) + (20 if volume_change_pct < 0 else 10))),
            ),
        )

        if volume_change_pct < -10:
            recommendation = (
                "Seu volume caiu junto com a evolução. Faça 1 semana de deload e retome com progressão de 2-3%."
            )
        else:
            recommendation = (
                "Sem ganho relevante de carga recente. Troque 1-2 acessórios "
                "e ajuste faixa de reps (ex.: 6-8) por 2 semanas."
            )

        detections.append(
            {
                "exercise_id": exercise_id,
                "exercise_name": payload["exercise_name"],
                "samples": len(samples),
                "baseline_1rm": round(baseline_best, 1),
                "recent_1rm": round(recent_best, 1),
                "improvement_pct": round(improvement_pct, 2),
                "baseline_volume_kg": round(baseline_avg_volume, 1),
                "recent_volume_kg": round(recent_avg_volume, 1),
                "volume_change_pct": round(volume_change_pct, 2),
                "risk_score": risk_score,
                "recommendation": recommendation,
            }
        )

    detections.sort(key=lambda item: item["risk_score"], reverse=True)

    return {
        "success": True,
        "data": {
            "period_days": period_days,
            "min_points": min_points,
            "min_improvement_pct": min_improvement_pct,
            "detected_count": len(detections),
            "exercises": detections[:10],
        },
    }
