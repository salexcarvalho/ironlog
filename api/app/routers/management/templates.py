"""Management router — templates."""

import json
import uuid
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from pydantic import BaseModel
from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.dependencies import get_current_user
from app.core.errors import not_found_error
from app.core.tenant import (
    TenantContext,
    require_templates_delete,
    require_templates_read,
    require_templates_write,
)
from app.models.exercise import ExerciseModel
from app.models.social import CommunityTemplateModel
from app.models.user import UserModel
from app.models.workout import (
    WorkoutTemplateExerciseModel,
    WorkoutTemplateModel,
)
from app.routers.management._common import _get_gym_user_ids

router = APIRouter()


# S8: WORKOUT TEMPLATES
# =============================================================================


class TemplateExerciseItem(BaseModel):
    exercise_id: str
    order_index: int = 0
    default_weight: float | None = None
    default_reps: int | None = None
    default_sets: int | None = None


class TemplateCreate(BaseModel):
    name: str
    description: str | None = None
    category: str = "Hipertrofia"
    intensity: str = "Intermediário"
    illustration_image: str | None = None
    exercises: list[TemplateExerciseItem] = []


class TemplateUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    category: str | None = None
    intensity: str | None = None
    illustration_image: str | None = None
    exercises: list[TemplateExerciseItem] | None = None


class TemplateExerciseResponse(BaseModel):
    exercise_id: str
    exercise_name: str
    order_index: int
    default_weight: float | None
    default_reps: int | None
    default_sets: int | None


class TemplateResponse(BaseModel):
    id: str
    name: str
    description: str | None
    category: str
    intensity: str
    illustration_image: str | None = None
    origin: str
    exercises: list[TemplateExerciseResponse]
    exercise_count: int
    created_at: str


class TemplateListResponse(BaseModel):
    items: list[TemplateResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class TemplateImageUploadResponse(BaseModel):
    image_url: str


ALLOWED_TEMPLATE_CATEGORIES = {"Hipertrofia", "Emagrecimento", "Força", "Funcional", "Cardio"}
ALLOWED_TEMPLATE_INTENSITIES = {"Iniciante", "Intermediário", "Avançado"}


def _normalize_template_category(value: str) -> str:
    normalized = (value or "").strip().title()
    if normalized not in ALLOWED_TEMPLATE_CATEGORIES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid category. Allowed: {', '.join(sorted(ALLOWED_TEMPLATE_CATEGORIES))}",
        )
    return normalized


def _normalize_template_intensity(value: str) -> str:
    normalized = (value or "").strip().title()
    if normalized not in ALLOWED_TEMPLATE_INTENSITIES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid intensity. Allowed: {', '.join(sorted(ALLOWED_TEMPLATE_INTENSITIES))}",
        )
    return normalized


async def _build_template_response(
    template: WorkoutTemplateModel,
    session: AsyncSession,
) -> TemplateResponse:
    ex_result = await session.execute(
        select(WorkoutTemplateExerciseModel, ExerciseModel.name)
        .outerjoin(ExerciseModel, WorkoutTemplateExerciseModel.exercise_id == ExerciseModel.id)
        .where(WorkoutTemplateExerciseModel.template_id == template.id)
        .order_by(WorkoutTemplateExerciseModel.order_index)
    )
    ex_rows = ex_result.all()
    ex_items = [
        TemplateExerciseResponse(
            exercise_id=te.exercise_id,
            exercise_name=exercise_name or "Exercício removido",
            order_index=te.order_index,
            default_weight=te.default_weight,
            default_reps=te.default_reps,
            default_sets=te.default_sets,
        )
        for te, exercise_name in ex_rows
    ]
    return TemplateResponse(
        id=template.id,
        name=template.name,
        description=template.description,
        category=template.category,
        intensity=template.intensity,
        illustration_image=template.illustration_image,
        origin="global" if template.user_id is None else "gym",
        exercises=ex_items,
        exercise_count=len(ex_items),
        created_at=template.created_at.isoformat(),
    )


@router.get("/management/workout-templates", response_model=TemplateListResponse)
async def list_templates(
    category: str | None = Query(None),
    intensity: str | None = Query(None),
    search: str | None = Query(None),
    origin: str | None = Query(None, pattern="^(all|global|gym)$"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=50),
    tenant_ctx: TenantContext = Depends(require_templates_read),
    session: AsyncSession = Depends(get_session),
):
    """List workout templates."""
    gym_user_ids = await _get_gym_user_ids(tenant_ctx, session)
    query = select(WorkoutTemplateModel).where(
        (WorkoutTemplateModel.user_id.is_(None)) | (WorkoutTemplateModel.user_id.in_(gym_user_ids))
    )
    if origin == "global":
        query = query.where(WorkoutTemplateModel.user_id.is_(None))
    elif origin == "gym":
        query = query.where(WorkoutTemplateModel.user_id.in_(gym_user_ids))

    if category:
        query = query.where(WorkoutTemplateModel.category == _normalize_template_category(category))
    if intensity:
        query = query.where(WorkoutTemplateModel.intensity == _normalize_template_intensity(intensity))
    if search and search.strip():
        like = f"%{search.strip()}%"
        query = query.where((WorkoutTemplateModel.name.ilike(like)) | (WorkoutTemplateModel.description.ilike(like)))

    total_result = await session.execute(select(func.count()).select_from(query.subquery()))
    total = int(total_result.scalar() or 0)
    offset = (page - 1) * page_size
    result = await session.execute(
        query.order_by(WorkoutTemplateModel.created_at.desc()).offset(offset).limit(page_size)
    )
    templates = result.scalars().all()
    items = [await _build_template_response(t, session) for t in templates]
    total_pages = max(1, (total + page_size - 1) // page_size)
    return TemplateListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.post("/management/workout-templates", response_model=TemplateResponse)
async def create_template(
    body: TemplateCreate,
    tenant_ctx: TenantContext = Depends(require_templates_write),
    session: AsyncSession = Depends(get_session),
):
    """Create a workout template with exercises."""
    t = WorkoutTemplateModel(
        id=f"tpl_{uuid.uuid4().hex[:8]}",
        name=body.name,
        description=body.description,
        category=_normalize_template_category(body.category),
        intensity=_normalize_template_intensity(body.intensity),
        illustration_image=body.illustration_image,
        user_id=tenant_ctx.membership.user_id if tenant_ctx.membership else None,
    )
    session.add(t)
    await session.flush()

    for ex in body.exercises:
        te = WorkoutTemplateExerciseModel(
            id=f"tplex_{uuid.uuid4().hex[:8]}",
            template_id=t.id,
            exercise_id=ex.exercise_id,
            order_index=ex.order_index,
            default_weight=ex.default_weight,
            default_reps=ex.default_reps,
            default_sets=ex.default_sets,
        )
        session.add(te)

    await session.commit()
    await session.refresh(t)
    return await _build_template_response(t, session)


@router.get("/management/workout-templates/{template_id}", response_model=TemplateResponse)
async def get_template(
    template_id: str,
    tenant_ctx: TenantContext = Depends(require_templates_read),
    session: AsyncSession = Depends(get_session),
):
    """Get template detail."""
    gym_user_ids = await _get_gym_user_ids(tenant_ctx, session)
    result = await session.execute(select(WorkoutTemplateModel).where(WorkoutTemplateModel.id == template_id))
    template = result.scalar_one_or_none()
    if not template or (template.user_id and template.user_id not in gym_user_ids):
        raise not_found_error("Template")
    return await _build_template_response(template, session)


@router.patch("/management/workout-templates/{template_id}", response_model=TemplateResponse)
async def update_template(
    template_id: str,
    body: TemplateUpdate,
    tenant_ctx: TenantContext = Depends(require_templates_write),
    session: AsyncSession = Depends(get_session),
):
    """Update template and optional exercise items."""
    gym_user_ids = await _get_gym_user_ids(tenant_ctx, session)
    result = await session.execute(select(WorkoutTemplateModel).where(WorkoutTemplateModel.id == template_id))
    template = result.scalar_one_or_none()
    if not template or (template.user_id and template.user_id not in gym_user_ids):
        raise not_found_error("Template")

    if body.name is not None:
        template.name = body.name
    if body.description is not None:
        template.description = body.description
    if body.category is not None:
        template.category = _normalize_template_category(body.category)
    if body.intensity is not None:
        template.intensity = _normalize_template_intensity(body.intensity)
    if body.illustration_image is not None:
        template.illustration_image = body.illustration_image
    template.updated_at = datetime.utcnow()

    if body.exercises is not None:
        existing_items = await session.execute(
            select(WorkoutTemplateExerciseModel).where(WorkoutTemplateExerciseModel.template_id == template_id)
        )
        for existing in existing_items.scalars().all():
            await session.delete(existing)
        for ex in body.exercises:
            session.add(
                WorkoutTemplateExerciseModel(
                    id=f"tplex_{uuid.uuid4().hex[:8]}",
                    template_id=template_id,
                    exercise_id=ex.exercise_id,
                    order_index=ex.order_index,
                    default_weight=ex.default_weight,
                    default_reps=ex.default_reps,
                    default_sets=ex.default_sets,
                )
            )

    await session.commit()
    await session.refresh(template)
    return await _build_template_response(template, session)


@router.post(
    "/management/workout-templates/{template_id}/illustration",
    response_model=TemplateImageUploadResponse,
)
async def upload_template_illustration(
    template_id: str,
    image: UploadFile = File(...),
    tenant_ctx: TenantContext = Depends(require_templates_write),
    session: AsyncSession = Depends(get_session),
):
    """Upload and persist template illustration image."""
    from minio.error import S3Error

    from app.services.storage import storage as _storage

    gym_user_ids = await _get_gym_user_ids(tenant_ctx, session)
    result = await session.execute(select(WorkoutTemplateModel).where(WorkoutTemplateModel.id == template_id))
    template = result.scalar_one_or_none()
    if not template or (template.user_id and template.user_id not in gym_user_ids):
        raise not_found_error("Template")

    max_size = 5 * 1024 * 1024  # 5 MB
    allowed_types = {"image/jpeg", "image/png", "image/webp", "image/svg+xml"}
    if image.content_type not in allowed_types:
        raise HTTPException(status_code=400, detail="Tipo de arquivo inválido.")

    image_bytes = await image.read()
    if len(image_bytes) > max_size:
        raise HTTPException(status_code=413, detail="Arquivo muito grande. Máximo: 5 MB.")

    suffix = Path(image.filename or "template").suffix or ".png"
    object_name = f"templates/{tenant_ctx.gym_id}/{uuid.uuid4().hex}{suffix}"

    try:
        image_url = _storage.upload_to(object_name, image_bytes, image.content_type or "image/png")
    except S3Error as exc:
        raise HTTPException(status_code=500, detail=f"Erro ao salvar imagem: {exc}")

    template.illustration_image = image_url
    template.updated_at = datetime.utcnow()
    await session.commit()
    return TemplateImageUploadResponse(image_url=image_url)


@router.delete("/management/workout-templates/{template_id}")
async def delete_template(
    template_id: str,
    tenant_ctx: TenantContext = Depends(require_templates_delete),
    session: AsyncSession = Depends(get_session),
):
    """Delete a workout template and its items."""
    gym_user_ids = await _get_gym_user_ids(tenant_ctx, session)
    result = await session.execute(select(WorkoutTemplateModel).where(WorkoutTemplateModel.id == template_id))
    template = result.scalar_one_or_none()
    if not template or (template.user_id and template.user_id not in gym_user_ids):
        raise not_found_error("Template")

    items_result = await session.execute(
        select(WorkoutTemplateExerciseModel).where(WorkoutTemplateExerciseModel.template_id == template_id)
    )
    for item in items_result.scalars().all():
        await session.delete(item)

    await session.delete(template)
    await session.commit()
    return {"success": True}


@router.post("/management/workout-templates/{template_id}/publish")
async def publish_template(
    template_id: str,
    tenant_ctx: TenantContext = Depends(require_templates_write),
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Submit template to governed community catalog (pending approval)."""
    gym_user_ids = await _get_gym_user_ids(tenant_ctx, session)
    result = await session.execute(select(WorkoutTemplateModel).where(WorkoutTemplateModel.id == template_id))
    template = result.scalar_one_or_none()
    if not template or (template.user_id and template.user_id not in gym_user_ids):
        raise not_found_error("Template")

    detail = await _build_template_response(template, session)

    existing = await session.execute(
        select(CommunityTemplateModel).where(
            and_(
                CommunityTemplateModel.author_user_id == user.id,
                CommunityTemplateModel.gym_id == tenant_ctx.gym_id,
                CommunityTemplateModel.name == template.name,
            )
        )
    )
    community = existing.scalar_one_or_none()
    payload = json.dumps(detail.model_dump())
    if community:
        community.description = template.description
        community.illustration_image = template.illustration_image
        community.total_exercises = detail.exercise_count
        community.payload_json = payload
        community.approval_status = "pending"
        community.source = "gym"
        community.updated_at = datetime.utcnow()
    else:
        community = CommunityTemplateModel(
            id=f"ct_{uuid.uuid4().hex[:10]}",
            author_user_id=user.id,
            gym_id=tenant_ctx.gym_id,
            name=template.name,
            description=template.description,
            illustration_image=template.illustration_image,
            workouts_count=1,
            total_exercises=detail.exercise_count,
            payload_json=payload,
            is_professional=tenant_ctx.role in ("professional", "manager", "owner"),
            approval_status="pending",
            source="gym",
        )
        session.add(community)

    await session.commit()
    return {
        "success": True,
        "community_template_id": community.id,
        "approval_status": "pending",
    }


class CommunityTemplateManagementResponse(BaseModel):
    id: str
    name: str
    description: str | None
    illustration_image: str | None = None
    author_user_id: str
    gym_id: str | None
    workouts_count: int
    total_exercises: int
    approval_status: str
    source: str
    created_at: str
    updated_at: str
    approved_by_user_id: str | None = None
    approved_at: str | None = None


def _community_to_response(template: CommunityTemplateModel) -> CommunityTemplateManagementResponse:
    return CommunityTemplateManagementResponse(
        id=template.id,
        name=template.name,
        description=template.description,
        illustration_image=template.illustration_image,
        author_user_id=template.author_user_id,
        gym_id=template.gym_id,
        workouts_count=template.workouts_count,
        total_exercises=template.total_exercises,
        approval_status=template.approval_status,
        source=template.source,
        created_at=template.created_at.isoformat(),
        updated_at=template.updated_at.isoformat(),
        approved_by_user_id=template.approved_by_user_id,
        approved_at=template.approved_at.isoformat() if template.approved_at else None,
    )


@router.get(
    "/management/community-templates",
    response_model=list[CommunityTemplateManagementResponse],
)
async def list_community_templates_for_management(
    status_filter: str | None = Query(None, alias="status"),
    scope: str = Query("all", pattern="^(all|global|gym)$"),
    tenant_ctx: TenantContext = Depends(require_templates_read),
    session: AsyncSession = Depends(get_session),
):
    """List governed community templates for management and moderation."""
    query = select(CommunityTemplateModel)

    if scope == "global":
        query = query.where(CommunityTemplateModel.gym_id.is_(None))
    elif scope == "gym":
        query = query.where(CommunityTemplateModel.gym_id == tenant_ctx.gym_id)
    else:
        query = query.where(
            (CommunityTemplateModel.gym_id.is_(None)) | (CommunityTemplateModel.gym_id == tenant_ctx.gym_id)
        )

    if status_filter:
        query = query.where(CommunityTemplateModel.approval_status == status_filter)

    query = query.order_by(CommunityTemplateModel.updated_at.desc()).limit(200)
    result = await session.execute(query)
    templates = result.scalars().all()
    return [_community_to_response(t) for t in templates]


@router.post(
    "/management/community-templates/{template_id}/approve",
    response_model=CommunityTemplateManagementResponse,
)
async def approve_community_template(
    template_id: str,
    tenant_ctx: TenantContext = Depends(require_templates_write),
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    if tenant_ctx.role != "owner":
        raise HTTPException(status_code=403, detail="Only owner can approve templates")

    result = await session.execute(select(CommunityTemplateModel).where(CommunityTemplateModel.id == template_id))
    template = result.scalar_one_or_none()
    if not template:
        raise not_found_error("Community template")
    if template.gym_id not in (None, tenant_ctx.gym_id):
        raise HTTPException(status_code=403, detail="Gym mismatch")

    template.approval_status = "approved"
    template.approved_by_user_id = user.id
    template.approved_at = datetime.utcnow()
    template.updated_at = datetime.utcnow()
    await session.commit()
    await session.refresh(template)
    return _community_to_response(template)


@router.post(
    "/management/community-templates/{template_id}/reject",
    response_model=CommunityTemplateManagementResponse,
)
async def reject_community_template(
    template_id: str,
    tenant_ctx: TenantContext = Depends(require_templates_write),
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    if tenant_ctx.role != "owner":
        raise HTTPException(status_code=403, detail="Only owner can reject templates")

    result = await session.execute(select(CommunityTemplateModel).where(CommunityTemplateModel.id == template_id))
    template = result.scalar_one_or_none()
    if not template:
        raise not_found_error("Community template")
    if template.gym_id not in (None, tenant_ctx.gym_id):
        raise HTTPException(status_code=403, detail="Gym mismatch")

    template.approval_status = "rejected"
    template.approved_by_user_id = user.id
    template.approved_at = datetime.utcnow()
    template.updated_at = datetime.utcnow()
    await session.commit()
    await session.refresh(template)
    return _community_to_response(template)


# =============================================================================
