"""IronLog API — Exercise library router with DB-backed data."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.dependencies import get_current_user
from app.core.seed_data import (
    DEFAULT_EXERCISE_ASSETS,
)
from app.models.exercise import ExerciseModel, MuscleGroupModel
from app.models.user import UserModel

router = APIRouter()


# ── Request Schemas ──


class CreateExerciseRequest(BaseModel):
    name: str
    muscle_group_id: str | None = None
    modality: str = "strength"
    tracking_type: str = "strength"
    image_asset: str | None = None


class UpdateExerciseRequest(BaseModel):
    name: str
    muscle_group_id: str | None = None
    modality: str = "strength"
    tracking_type: str = "strength"
    image_asset: str | None = None


# ── Endpoints ──


@router.get("/")
async def list_exercises(
    muscle_group: str | None = Query(None),
    modality: str | None = Query(None),
    tracking_type: str | None = Query(None),
    search: str | None = Query(None),
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """List exercise library with optional filters."""
    query = select(ExerciseModel).where(ExerciseModel.is_default.is_(True))

    if muscle_group:
        query = query.where(ExerciseModel.muscle_group_id == muscle_group)
    if modality:
        query = query.where(ExerciseModel.modality == modality)
    if tracking_type:
        query = query.where(ExerciseModel.tracking_type == tracking_type)

    if search:
        # Use func.lower() for cross-database compatibility (SQLite + PostgreSQL)
        query = query.where(func.lower(ExerciseModel.name).like(f"%{search.lower()}%"))

    query = query.order_by(ExerciseModel.name)
    result = await session.execute(query)
    exercises = result.scalars().all()

    return {
        "success": True,
        "data": [
            {
                "id": e.id,
                "name": e.name,
                "muscle_group": e.muscle_group_id,
                "modality": e.modality,
                "tracking_type": e.tracking_type,
                "image_asset": e.image_asset,
                "is_default": e.is_default,
            }
            for e in exercises
        ],
    }


@router.get("/muscle-groups")
async def list_muscle_groups(
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """List the global muscle group catalog.

    Este router é a superfície de catálogo do app: a rota irmã `GET /exercises/`
    filtra `is_default`, servindo só o catálogo global. Esta não filtrava nada,
    e desde que `muscle_groups` ganhou `gym_id` isso passou a devolver os grupos
    de todas as academias para qualquer usuário autenticado — inclusive quem não
    tem vínculo nenhum com elas. Grupo de academia sai por
    `GET /management/muscle-groups`, que resolve o tenant.
    """
    result = await session.execute(select(MuscleGroupModel).where(MuscleGroupModel.gym_id.is_(None)))
    groups = result.scalars().all()

    return {
        "success": True,
        "data": [{"id": g.id, "name": g.name, "color_hex": g.color_hex} for g in groups],
    }


@router.post("/", status_code=status.HTTP_201_CREATED)
async def create_custom_exercise(
    data: CreateExerciseRequest,
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Create a custom exercise."""
    exercise_id = f"ex_custom_{uuid.uuid4().hex[:8]}"

    exercise = ExerciseModel(
        id=exercise_id,
        name=data.name,
        muscle_group_id=data.muscle_group_id,
        modality=data.modality,
        tracking_type=data.tracking_type,
        image_asset=data.image_asset or DEFAULT_EXERCISE_ASSETS.get(data.modality, DEFAULT_EXERCISE_ASSETS["strength"]),
        is_default=False,
        user_id=user.id,
    )

    session.add(exercise)
    await session.commit()
    await session.refresh(exercise)

    return {
        "success": True,
        "data": {
            "id": exercise.id,
            "name": exercise.name,
            "muscle_group": exercise.muscle_group_id,
            "modality": exercise.modality,
            "tracking_type": exercise.tracking_type,
            "image_asset": exercise.image_asset,
            "is_default": exercise.is_default,
        },
    }


@router.patch("/{exercise_id}")
async def update_custom_exercise(
    exercise_id: str,
    data: UpdateExerciseRequest,
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Update a custom exercise owned by current user."""
    result = await session.execute(select(ExerciseModel).where(ExerciseModel.id == exercise_id))
    exercise = result.scalar_one_or_none()

    if not exercise:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Exercise not found",
        )
    if exercise.is_default:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Default exercises cannot be edited",
        )
    if exercise.user_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this exercise",
        )

    exercise.name = data.name
    exercise.muscle_group_id = data.muscle_group_id
    exercise.modality = data.modality
    exercise.tracking_type = data.tracking_type
    exercise.image_asset = data.image_asset or DEFAULT_EXERCISE_ASSETS.get(
        data.modality,
        DEFAULT_EXERCISE_ASSETS["strength"],
    )

    session.add(exercise)
    await session.commit()
    await session.refresh(exercise)

    return {
        "success": True,
        "data": {
            "id": exercise.id,
            "name": exercise.name,
            "muscle_group": exercise.muscle_group_id,
            "modality": exercise.modality,
            "tracking_type": exercise.tracking_type,
            "image_asset": exercise.image_asset,
            "is_default": exercise.is_default,
        },
    }
