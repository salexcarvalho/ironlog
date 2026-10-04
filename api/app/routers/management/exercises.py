"""Management router — exercises."""

import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from pydantic import BaseModel
from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.errors import not_found_error
from app.core.tenant import (
    TenantContext,
    require_exercises_delete,
    require_exercises_read,
    require_exercises_write,
    require_muscle_groups_read,
    require_muscle_groups_write,
)
from app.models.exercise import ExerciseModel, MuscleGroupModel
from app.routers.management._common import _get_gym_user_ids

router = APIRouter()


# =============================================================================
# S7: EXERCISES + MUSCLE GROUPS
# =============================================================================


class ExerciseResponse(BaseModel):
    id: str
    name: str
    muscle_group_id: str | None
    muscle_group_name: str | None
    modality: str
    tracking_type: str
    image_asset: str | None
    is_default: bool
    origin: str
    source_exercise_id: str | None = None
    created_at: str


class ExerciseCreate(BaseModel):
    name: str
    muscle_group_id: str | None = None
    modality: str = "strength"
    tracking_type: str = "strength"
    image_asset: str | None = None


class ExerciseUpdate(BaseModel):
    name: str | None = None
    muscle_group_id: str | None = None
    modality: str | None = None
    tracking_type: str | None = None
    image_asset: str | None = None


class ExerciseListResponse(BaseModel):
    items: list[ExerciseResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class ExerciseImageUploadResponse(BaseModel):
    image_url: str


class MuscleGroupResponse(BaseModel):
    id: str
    name: str
    color_hex: str
    exercise_count: int = 0


class MuscleGroupCreate(BaseModel):
    name: str
    color_hex: str = "#888888"


class MuscleGroupUpdate(BaseModel):
    name: str | None = None
    color_hex: str | None = None


@router.get("/management/muscle-groups", response_model=list[MuscleGroupResponse])
async def list_muscle_groups(
    tenant_ctx: TenantContext = Depends(require_muscle_groups_read),
    session: AsyncSession = Depends(get_session),
):
    """List all muscle groups (global + gym-custom)."""

    result = await session.execute(select(MuscleGroupModel).order_by(MuscleGroupModel.name))
    groups = result.scalars().all()

    items = []
    for g in groups:
        count_result = await session.execute(select(func.count()).where(ExerciseModel.muscle_group_id == g.id))
        items.append(
            MuscleGroupResponse(
                id=g.id,
                name=g.name,
                color_hex=g.color_hex,
                exercise_count=count_result.scalar() or 0,
            )
        )
    return items


@router.post("/management/muscle-groups", response_model=MuscleGroupResponse)
async def create_muscle_group(
    body: MuscleGroupCreate,
    tenant_ctx: TenantContext = Depends(require_muscle_groups_write),
    session: AsyncSession = Depends(get_session),
):
    """Create a custom muscle group."""

    mg = MuscleGroupModel(
        id=f"mg_custom_{uuid.uuid4().hex[:8]}",
        name=body.name,
        color_hex=body.color_hex,
    )
    session.add(mg)
    await session.commit()
    await session.refresh(mg)

    return MuscleGroupResponse(id=mg.id, name=mg.name, color_hex=mg.color_hex)


@router.patch("/management/muscle-groups/{muscle_group_id}", response_model=MuscleGroupResponse)
async def update_muscle_group(
    muscle_group_id: str,
    body: MuscleGroupUpdate,
    tenant_ctx: TenantContext = Depends(require_muscle_groups_write),
    session: AsyncSession = Depends(get_session),
):
    """Update a muscle group."""
    result = await session.execute(select(MuscleGroupModel).where(MuscleGroupModel.id == muscle_group_id))
    mg = result.scalar_one_or_none()
    if not mg:
        raise not_found_error("Muscle group")

    if body.name is not None:
        mg.name = body.name
    if body.color_hex is not None:
        mg.color_hex = body.color_hex

    await session.commit()
    await session.refresh(mg)

    count_result = await session.execute(select(func.count()).where(ExerciseModel.muscle_group_id == mg.id))
    return MuscleGroupResponse(
        id=mg.id,
        name=mg.name,
        color_hex=mg.color_hex,
        exercise_count=count_result.scalar() or 0,
    )


def _exercise_origin(exercise: ExerciseModel) -> str:
    if exercise.is_default:
        return "global"
    if exercise.source_exercise_id:
        return "override"
    return "custom"


@router.get("/management/exercises", response_model=ExerciseListResponse)
async def list_exercises(
    muscle_group_id: str | None = Query(None),
    search: str | None = Query(None),
    origin: str | None = Query(None, pattern="^(global|custom|override)$"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=50),
    tenant_ctx: TenantContext = Depends(require_exercises_read),
    session: AsyncSession = Depends(get_session),
):
    """List exercises (global defaults + gym scoped custom/override) with pagination."""
    gym_user_ids = await _get_gym_user_ids(tenant_ctx, session)
    query = select(ExerciseModel).where(
        or_(
            ExerciseModel.is_default == True,
            ExerciseModel.gym_id == tenant_ctx.gym_id,
            and_(
                ExerciseModel.is_default == False,
                ExerciseModel.gym_id.is_(None),
                ExerciseModel.user_id.in_(gym_user_ids),
            ),
        )
    )

    if muscle_group_id:
        query = query.where(ExerciseModel.muscle_group_id == muscle_group_id)
    if search:
        query = query.where(ExerciseModel.name.ilike(f"%{search}%"))
    if origin == "global":
        query = query.where(ExerciseModel.is_default == True)
    elif origin == "override":
        query = query.where(
            and_(
                ExerciseModel.is_default == False,
                ExerciseModel.source_exercise_id.is_not(None),
            )
        )
    elif origin == "custom":
        query = query.where(
            and_(
                ExerciseModel.is_default == False,
                ExerciseModel.source_exercise_id.is_(None),
            )
        )

    total_result = await session.execute(select(func.count()).select_from(query.subquery()))
    total = int(total_result.scalar() or 0)

    offset = (page - 1) * page_size
    result = await session.execute(query.order_by(ExerciseModel.name).offset(offset).limit(page_size))
    exercises = list(result.scalars().all())

    # Fetch muscle group names
    mg_ids = [e.muscle_group_id for e in exercises if e.muscle_group_id]
    mg_names = {}
    if mg_ids:
        mg_result = await session.execute(
            select(MuscleGroupModel.id, MuscleGroupModel.name).where(MuscleGroupModel.id.in_(set(mg_ids)))
        )
        mg_names = dict(mg_result.all())

    items: list[ExerciseResponse] = []
    for e in exercises:
        items.append(
            ExerciseResponse(
                id=e.id,
                name=e.name,
                muscle_group_id=e.muscle_group_id,
                muscle_group_name=mg_names.get(e.muscle_group_id),
                modality=e.modality,
                tracking_type=e.tracking_type,
                image_asset=e.image_asset,
                is_default=e.is_default,
                origin=_exercise_origin(e),
                source_exercise_id=e.source_exercise_id,
                created_at=e.created_at.isoformat(),
            )
        )
    total_pages = max(1, (total + page_size - 1) // page_size)
    return ExerciseListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.post("/management/exercises", response_model=ExerciseResponse)
async def create_exercise(
    body: ExerciseCreate,
    tenant_ctx: TenantContext = Depends(require_exercises_write),
    session: AsyncSession = Depends(get_session),
):
    """Create a custom exercise for this gym."""

    ex = ExerciseModel(
        id=f"ex_custom_{uuid.uuid4().hex[:8]}",
        name=body.name,
        muscle_group_id=body.muscle_group_id,
        modality=body.modality,
        tracking_type=body.tracking_type,
        image_asset=body.image_asset,
        is_default=False,
        user_id=tenant_ctx.membership.user_id if tenant_ctx.membership else None,
        gym_id=tenant_ctx.gym_id,
    )
    session.add(ex)
    await session.commit()
    await session.refresh(ex)

    mg_name = None
    if ex.muscle_group_id:
        mg_result = await session.execute(
            select(MuscleGroupModel.name).where(MuscleGroupModel.id == ex.muscle_group_id)
        )
        mg_name = mg_result.scalar_one_or_none()

    return ExerciseResponse(
        id=ex.id,
        name=ex.name,
        muscle_group_id=ex.muscle_group_id,
        muscle_group_name=mg_name,
        modality=ex.modality,
        tracking_type=ex.tracking_type,
        image_asset=ex.image_asset,
        is_default=ex.is_default,
        origin=_exercise_origin(ex),
        source_exercise_id=ex.source_exercise_id,
        created_at=ex.created_at.isoformat(),
    )


@router.patch("/management/exercises/{exercise_id}", response_model=ExerciseResponse)
async def update_exercise(
    exercise_id: str,
    body: ExerciseUpdate,
    tenant_ctx: TenantContext = Depends(require_exercises_write),
    session: AsyncSession = Depends(get_session),
):
    """Update exercise. Global exercise edition creates gym override."""
    result = await session.execute(select(ExerciseModel).where(ExerciseModel.id == exercise_id))
    ex = result.scalar_one_or_none()
    if not ex:
        raise not_found_error("Exercise")

    is_gym_owned = ex.gym_id == tenant_ctx.gym_id or (
        ex.gym_id is None
        and ex.is_default is False
        and ex.user_id == (tenant_ctx.membership.user_id if tenant_ctx.membership else None)
    )
    if ex.is_default:
        override = ExerciseModel(
            id=f"ex_override_{uuid.uuid4().hex[:10]}",
            name=body.name if body.name is not None else ex.name,
            muscle_group_id=body.muscle_group_id if body.muscle_group_id is not None else ex.muscle_group_id,
            modality=body.modality if body.modality is not None else ex.modality,
            tracking_type=body.tracking_type if body.tracking_type is not None else ex.tracking_type,
            image_asset=body.image_asset if body.image_asset is not None else ex.image_asset,
            is_default=False,
            user_id=tenant_ctx.membership.user_id if tenant_ctx.membership else None,
            gym_id=tenant_ctx.gym_id,
            source_exercise_id=ex.id,
        )
        session.add(override)
        await session.commit()
        await session.refresh(override)
        ex = override
    elif is_gym_owned:
        if body.name is not None:
            ex.name = body.name
        if body.muscle_group_id is not None:
            ex.muscle_group_id = body.muscle_group_id
        if body.modality is not None:
            ex.modality = body.modality
        if body.tracking_type is not None:
            ex.tracking_type = body.tracking_type
        if body.image_asset is not None:
            ex.image_asset = body.image_asset
        await session.commit()
        await session.refresh(ex)
    else:
        raise HTTPException(status_code=403, detail="Exercise does not belong to current gym")

    mg_name = None
    if ex.muscle_group_id:
        mg_result = await session.execute(
            select(MuscleGroupModel.name).where(MuscleGroupModel.id == ex.muscle_group_id)
        )
        mg_name = mg_result.scalar_one_or_none()

    return ExerciseResponse(
        id=ex.id,
        name=ex.name,
        muscle_group_id=ex.muscle_group_id,
        muscle_group_name=mg_name,
        modality=ex.modality,
        tracking_type=ex.tracking_type,
        image_asset=ex.image_asset,
        is_default=ex.is_default,
        origin=_exercise_origin(ex),
        source_exercise_id=ex.source_exercise_id,
        created_at=ex.created_at.isoformat(),
    )


@router.post("/management/exercises/{exercise_id}/override", response_model=ExerciseResponse)
async def override_exercise(
    exercise_id: str,
    body: ExerciseUpdate,
    tenant_ctx: TenantContext = Depends(require_exercises_write),
    session: AsyncSession = Depends(get_session),
):
    """Explicitly create gym override from a global exercise."""
    result = await session.execute(select(ExerciseModel).where(ExerciseModel.id == exercise_id))
    base = result.scalar_one_or_none()
    if not base:
        raise not_found_error("Exercise")
    if not base.is_default:
        raise HTTPException(status_code=400, detail="Only global exercises can be overridden")

    override = ExerciseModel(
        id=f"ex_override_{uuid.uuid4().hex[:10]}",
        name=body.name if body.name is not None else base.name,
        muscle_group_id=body.muscle_group_id if body.muscle_group_id is not None else base.muscle_group_id,
        modality=body.modality if body.modality is not None else base.modality,
        tracking_type=body.tracking_type if body.tracking_type is not None else base.tracking_type,
        image_asset=body.image_asset if body.image_asset is not None else base.image_asset,
        is_default=False,
        user_id=tenant_ctx.membership.user_id if tenant_ctx.membership else None,
        gym_id=tenant_ctx.gym_id,
        source_exercise_id=base.id,
    )
    session.add(override)
    await session.commit()
    await session.refresh(override)

    mg_name = None
    if override.muscle_group_id:
        mg_result = await session.execute(
            select(MuscleGroupModel.name).where(MuscleGroupModel.id == override.muscle_group_id)
        )
        mg_name = mg_result.scalar_one_or_none()

    return ExerciseResponse(
        id=override.id,
        name=override.name,
        muscle_group_id=override.muscle_group_id,
        muscle_group_name=mg_name,
        modality=override.modality,
        tracking_type=override.tracking_type,
        image_asset=override.image_asset,
        is_default=override.is_default,
        origin=_exercise_origin(override),
        source_exercise_id=override.source_exercise_id,
        created_at=override.created_at.isoformat(),
    )


@router.post("/management/uploads/exercise-image", response_model=ExerciseImageUploadResponse)
async def upload_exercise_image(
    image: UploadFile = File(...),
    tenant_ctx: TenantContext = Depends(require_exercises_write),
):
    """Upload exercise image and return public URL."""
    from minio.error import S3Error

    from app.services.storage import storage as _storage

    max_size = 5 * 1024 * 1024  # 5 MB
    allowed_types = {"image/jpeg", "image/png", "image/webp", "image/svg+xml"}
    if image.content_type not in allowed_types:
        raise HTTPException(status_code=400, detail="Tipo de arquivo inválido.")

    image_bytes = await image.read()
    if len(image_bytes) > max_size:
        raise HTTPException(status_code=413, detail="Arquivo muito grande. Máximo: 5 MB.")

    suffix = Path(image.filename or "exercise").suffix or ".png"
    object_name = f"exercises/{tenant_ctx.gym_id}/{uuid.uuid4().hex}{suffix}"

    try:
        image_url = _storage.upload_to(object_name, image_bytes, image.content_type or "image/png")
    except S3Error as exc:
        raise HTTPException(status_code=500, detail=f"Erro ao salvar imagem: {exc}")

    return ExerciseImageUploadResponse(image_url=image_url)


@router.delete("/management/exercises/{exercise_id}")
async def delete_exercise(
    exercise_id: str,
    tenant_ctx: TenantContext = Depends(require_exercises_delete),
    session: AsyncSession = Depends(get_session),
):
    """Delete a non-default exercise."""
    result = await session.execute(select(ExerciseModel).where(ExerciseModel.id == exercise_id))
    ex = result.scalar_one_or_none()
    if not ex:
        raise not_found_error("Exercise")
    if ex.is_default:
        raise HTTPException(status_code=400, detail="Default exercise cannot be deleted")
    if ex.gym_id not in (None, tenant_ctx.gym_id):
        raise HTTPException(status_code=403, detail="Exercise does not belong to current gym")

    await session.delete(ex)
    await session.commit()
    return {"success": True}


# =============================================================================
