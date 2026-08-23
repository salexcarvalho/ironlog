"""IronLog API — Sync router with real DB persistence.

Handles offline→cloud data synchronization.
Strategy: last-write-wins with conflict detection.
"""

import uuid

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.datetime_utils import parse_iso_to_naive_utc, utc_now_iso, utc_now_naive
from app.core.dependencies import get_current_user
from app.core.rate_limiter import sync_rate_limit
from app.models.sync import (
    SyncedItem,
    SyncPullResponse,
    SyncPushRequest,
    SyncPushResponse,
    SyncResolveRequest,
    SyncResolveResponse,
)
from app.models.user import UserModel
from app.models.workout import SyncLogModel, WorkoutSessionExerciseModel, WorkoutSessionModel

router = APIRouter()


def _now_iso() -> str:
    return utc_now_iso()


async def _replace_session_exercises(
    session_id: str,
    exercises: list[dict],
    db: AsyncSession,
) -> None:
    """Replace session exercises atomically for sync upsert."""
    await db.execute(
        delete(WorkoutSessionExerciseModel).where(
            WorkoutSessionExerciseModel.session_id == session_id,
        )
    )

    for idx, exercise in enumerate(exercises):
        db.add(
            WorkoutSessionExerciseModel(
                id=exercise.get("id") or f"wse_{uuid.uuid4().hex[:12]}",
                session_id=session_id,
                exercise_id=exercise.get("exercise_id", ""),
                weight_kg=exercise.get("weight_kg"),
                reps=exercise.get("reps"),
                sets=exercise.get("sets"),
                order_index=exercise.get("order_index", idx),
                notes=exercise.get("notes"),
                is_completed=exercise.get("is_completed", True),
            )
        )


async def _process_create_op(op, user_id: str, session: AsyncSession) -> SyncedItem:
    """Process a 'create' sync operation."""
    if op.entity == "workout_session":
        data = op.data
        requested_id = data.get("id") or op.id
        server_id = requested_id

        existing = await session.execute(
            select(WorkoutSessionModel).where(
                WorkoutSessionModel.id == requested_id,
                WorkoutSessionModel.user_id == user_id,
            )
        )
        if existing.scalar_one_or_none() is not None:
            server_id = f"ws_{uuid.uuid4().hex[:12]}"

        session_model = WorkoutSessionModel(
            id=server_id,
            user_id=user_id,
            template_id=data.get("template_id"),
            name=data.get("name", "Workout"),
            started_at=parse_iso_to_naive_utc(data["started_at"]) if data.get("started_at") else utc_now_naive(),
            finished_at=parse_iso_to_naive_utc(data["finished_at"]) if data.get("finished_at") else None,
            duration_minutes=data.get("duration_minutes"),
            total_volume_kg=data.get("total_volume_kg", 0.0),
            notes=data.get("notes"),
            is_synced=True,
        )
        session.add(session_model)
        await session.flush()
        await _replace_session_exercises(
            session_id=session_model.id,
            exercises=data.get("exercises", []),
            db=session,
        )
        return SyncedItem(local_id=op.id, server_id=session_model.id, status="ok")

    return SyncedItem(local_id=op.id, server_id=op.id, status="error")


async def _process_update_op(op, user_id: str, session: AsyncSession) -> SyncedItem:
    """Process an 'update' sync operation."""
    if op.entity != "workout_session":
        return SyncedItem(local_id=op.id, server_id=op.id, status="error")

    result = await session.execute(
        select(WorkoutSessionModel).where(
            WorkoutSessionModel.id == op.id,
            WorkoutSessionModel.user_id == user_id,
        )
    )
    session_model = result.scalar_one_or_none()
    if session_model is None:
        return SyncedItem(local_id=op.id, server_id=op.id, status="error")

    data = op.data
    if "name" in data:
        session_model.name = data["name"]
    if "template_id" in data:
        session_model.template_id = data.get("template_id")
    if "started_at" in data and data["started_at"]:
        session_model.started_at = parse_iso_to_naive_utc(data["started_at"])
    if "finished_at" in data:
        session_model.finished_at = parse_iso_to_naive_utc(data["finished_at"]) if data["finished_at"] else None
    if "duration_minutes" in data:
        session_model.duration_minutes = data.get("duration_minutes")
    if "total_volume_kg" in data:
        session_model.total_volume_kg = data.get("total_volume_kg", 0.0)
    if "notes" in data:
        session_model.notes = data.get("notes")

    session_model.updated_at = utc_now_naive()
    session_model.is_synced = True

    if "exercises" in data and isinstance(data["exercises"], list):
        await _replace_session_exercises(
            session_id=session_model.id,
            exercises=data["exercises"],
            db=session,
        )

    return SyncedItem(local_id=op.id, server_id=session_model.id, status="ok")


async def _process_delete_op(op, user_id: str, session: AsyncSession) -> SyncedItem:
    """Process a 'delete' sync operation."""
    if op.entity != "workout_session":
        return SyncedItem(local_id=op.id, server_id=op.id, status="error")

    result = await session.execute(
        select(WorkoutSessionModel).where(
            WorkoutSessionModel.id == op.id,
            WorkoutSessionModel.user_id == user_id,
        )
    )
    session_model = result.scalar_one_or_none()
    if session_model is None:
        return SyncedItem(local_id=op.id, server_id=op.id, status="error")

    await session.execute(
        delete(WorkoutSessionExerciseModel).where(
            WorkoutSessionExerciseModel.session_id == session_model.id,
        )
    )
    await session.delete(session_model)
    return SyncedItem(local_id=op.id, server_id=op.id, status="ok")


# ── Endpoints ──


@router.post("/push", response_model=SyncPushResponse)
@sync_rate_limit
async def sync_push(
    request: Request,
    response: Response,
    data: SyncPushRequest,
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Push local changes to cloud.

    Client sends all operations performed since last sync.
    Server processes each operation and persists to database.
    """
    synced = []
    conflicts = []

    for op in data.operations:
        try:
            if op.type == "create":
                result = await _process_create_op(op, user.id, session)
            elif op.type == "update":
                result = await _process_update_op(op, user.id, session)
            elif op.type == "delete":
                result = await _process_delete_op(op, user.id, session)
            else:
                result = SyncedItem(local_id=op.id, server_id=op.id, status="error")

            synced.append(result)
        except Exception:
            synced.append(SyncedItem(local_id=op.id, server_id=op.id, status="error"))

    await session.commit()

    return SyncPushResponse(
        synced=synced,
        conflicts=conflicts,
        server_timestamp=_now_iso(),
    )


@router.get("/pull", response_model=SyncPullResponse)
@sync_rate_limit
async def sync_pull(
    request: Request,
    response: Response,
    last_sync_at: str | None = None,
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Pull server changes since last sync.

    Returns all entities modified on the server since `last_sync_at`.
    """
    query = select(WorkoutSessionModel).where(
        WorkoutSessionModel.user_id == user.id,
        WorkoutSessionModel.is_synced.is_(True),
    )

    if last_sync_at:
        try:
            since = parse_iso_to_naive_utc(last_sync_at)
            query = query.where(WorkoutSessionModel.updated_at > since)
        except (ValueError, TypeError):
            pass

    result = await session.execute(query.order_by(WorkoutSessionModel.updated_at.desc()))
    sessions = result.scalars().all()

    session_ids = [s.id for s in sessions]
    exercises_by_session: dict[str, list[dict]] = {session_id: [] for session_id in session_ids}
    if session_ids:
        exercises_result = await session.execute(
            select(WorkoutSessionExerciseModel).where(
                WorkoutSessionExerciseModel.session_id.in_(session_ids)
            )
        )
        for exercise in exercises_result.scalars().all():
            exercises_by_session.setdefault(exercise.session_id, []).append(
                {
                    "id": exercise.id,
                    "exercise_id": exercise.exercise_id,
                    "weight_kg": exercise.weight_kg,
                    "reps": exercise.reps,
                    "sets": exercise.sets,
                    "order_index": exercise.order_index,
                    "notes": exercise.notes,
                    "is_completed": exercise.is_completed,
                }
            )

    return SyncPullResponse(
        workout_sessions=[
            {
                "id": s.id,
                "name": s.name,
                "started_at": s.started_at.isoformat(),
                "finished_at": s.finished_at.isoformat() if s.finished_at else None,
                "duration_minutes": s.duration_minutes,
                "total_volume_kg": s.total_volume_kg,
                "exercises": exercises_by_session.get(s.id, []),
                "updated_at": s.updated_at.isoformat(),
            }
            for s in sessions
        ],
        workout_templates=[],
        achievements=[],
        has_more=False,
        server_timestamp=_now_iso(),
    )


@router.post("/resolve", response_model=SyncResolveResponse)
@sync_rate_limit
async def sync_resolve(
    request: Request,
    response: Response,
    data: SyncResolveRequest,
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Resolve a sync conflict manually."""
    if data.entity != "workout_session":
        return SyncResolveResponse(
            resolved_id=data.id,
            resolution="unsupported",
        )

    result = await session.execute(
        select(WorkoutSessionModel).where(
            WorkoutSessionModel.id == data.id,
            WorkoutSessionModel.user_id == user.id,
        )
    )
    session_model = result.scalar_one_or_none()
    if session_model is None:
        return SyncResolveResponse(
            resolved_id=data.id,
            resolution="not_found",
        )

    if data.resolution in ("local", "custom") and data.custom_data:
        payload = data.custom_data
        if "name" in payload:
            session_model.name = payload["name"]
        if "template_id" in payload:
            session_model.template_id = payload.get("template_id")
        if "started_at" in payload and payload["started_at"]:
            session_model.started_at = parse_iso_to_naive_utc(payload["started_at"])
        if "finished_at" in payload:
            session_model.finished_at = (
                parse_iso_to_naive_utc(payload["finished_at"])
                if payload["finished_at"]
                else None
            )
        if "duration_minutes" in payload:
            session_model.duration_minutes = payload.get("duration_minutes")
        if "total_volume_kg" in payload:
            session_model.total_volume_kg = payload.get("total_volume_kg", 0.0)
        if "notes" in payload:
            session_model.notes = payload.get("notes")
        if "exercises" in payload and isinstance(payload["exercises"], list):
            await _replace_session_exercises(
                session_id=session_model.id,
                exercises=payload["exercises"],
                db=session,
            )

    session_model.updated_at = utc_now_naive()
    await session.commit()

    return SyncResolveResponse(
        resolved_id=data.id,
        resolution=data.resolution,
    )


@router.get("/status")
async def sync_status(
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Get current sync status for the user."""
    pending = await session.execute(
        select(SyncLogModel).where(
            SyncLogModel.user_id == user.id,
            SyncLogModel.is_synced.is_(False),
        )
    )
    pending_count = len(pending.scalars().all())

    return {
        "success": True,
        "data": {
            "last_sync_at": None,
            "pending_operations": pending_count,
            "sync_enabled": True,
        },
    }
