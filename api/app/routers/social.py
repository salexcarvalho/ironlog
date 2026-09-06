"""IronLog API — Social feed and community template router."""

import json
import uuid

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.datetime_utils import utc_now_naive
from app.core.dependencies import get_current_user
from app.core.errors import ERROS_DE_STORAGE, storage_error
from app.core.uploads import read_validated_image
from app.models.social import (
    CommunityTemplateModel,
    SharedWorkoutLikeModel,
    SharedWorkoutModel,
    UserFollowModel,
)
from app.models.user import UserModel
from app.models.workout import (
    WorkoutSessionModel,
    WorkoutTemplateExerciseModel,
    WorkoutTemplateModel,
)

router = APIRouter()


class ShareWorkoutRequest(BaseModel):
    caption: str | None = Field(default=None, max_length=280)


class PublishCommunityTemplateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=500)
    workouts_count: int = Field(default=1, ge=1, le=30)
    total_exercises: int = Field(default=0, ge=0, le=400)
    illustration_image: str | None = Field(default=None, max_length=400)
    payload: dict | None = None


def _safe_json_load(raw: str | None) -> dict:
    if not raw:
        return {}
    try:
        decoded = json.loads(raw)
        if isinstance(decoded, dict):
            return decoded
    except (json.JSONDecodeError, TypeError):
        pass
    return {}


@router.get("/social/feed")
async def get_social_feed(
    filter: str = Query("recent", pattern="^(recent|trending|following)$"),
    limit: int = Query(20, ge=1, le=50),
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Get social feed entries."""
    shared_query = select(SharedWorkoutModel)

    if filter == "following":
        followed_ids_result = await session.execute(
            select(UserFollowModel.followed_user_id).where(
                UserFollowModel.follower_user_id == user.id,
            )
        )
        followed_ids = list(followed_ids_result.scalars().all())
        if not followed_ids:
            return {"success": True, "data": []}
        shared_query = shared_query.where(SharedWorkoutModel.user_id.in_(followed_ids))

    if filter == "trending":
        shared_query = shared_query.order_by(
            SharedWorkoutModel.likes_count.desc(),
            SharedWorkoutModel.created_at.desc(),
        )
    else:
        shared_query = shared_query.order_by(SharedWorkoutModel.created_at.desc())

    shared_rows = (await session.execute(shared_query.limit(limit))).scalars().all()

    if not shared_rows:
        return {"success": True, "data": []}

    user_ids = {row.user_id for row in shared_rows}
    session_ids = {row.workout_session_id for row in shared_rows}
    shared_ids = [row.id for row in shared_rows]

    users_result = await session.execute(select(UserModel).where(UserModel.id.in_(user_ids)))
    users_by_id = {u.id: u for u in users_result.scalars().all()}

    workouts_result = await session.execute(select(WorkoutSessionModel).where(WorkoutSessionModel.id.in_(session_ids)))
    workouts_by_id = {w.id: w for w in workouts_result.scalars().all()}

    likes_result = await session.execute(
        select(SharedWorkoutLikeModel.shared_workout_id).where(
            SharedWorkoutLikeModel.shared_workout_id.in_(shared_ids),
            SharedWorkoutLikeModel.user_id == user.id,
        )
    )
    liked_ids = set(likes_result.scalars().all())

    payload = []
    for row in shared_rows:
        author = users_by_id.get(row.user_id)
        workout = workouts_by_id.get(row.workout_session_id)
        if author is None or workout is None:
            continue
        payload.append(
            {
                "id": row.id,
                "caption": row.caption,
                "image_url": row.image_url,
                "likes_count": row.likes_count,
                "liked_by_me": row.id in liked_ids,
                "created_at": row.created_at.isoformat(),
                "user": {
                    "id": author.id,
                    "name": author.name,
                    "avatar_url": author.avatar_url,
                },
                "workout": {
                    "id": workout.id,
                    "name": workout.name,
                    "duration_minutes": workout.duration_minutes,
                    "total_volume_kg": workout.total_volume_kg,
                    "started_at": workout.started_at.isoformat(),
                },
            }
        )

    return {"success": True, "data": payload}


@router.post("/social/workouts/{workout_session_id}/share")
async def share_workout(
    workout_session_id: str,
    caption: str | None = Form(default=None, max_length=280),
    image: UploadFile | None = File(default=None),
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Share one of the current user's workouts to social feed."""
    workout_result = await session.execute(
        select(WorkoutSessionModel).where(
            WorkoutSessionModel.id == workout_session_id,
            WorkoutSessionModel.user_id == user.id,
        )
    )
    workout = workout_result.scalar_one_or_none()
    if workout is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workout not found",
        )

    shared_result = await session.execute(
        select(SharedWorkoutModel).where(
            SharedWorkoutModel.user_id == user.id,
            SharedWorkoutModel.workout_session_id == workout_session_id,
        )
    )
    shared = shared_result.scalar_one_or_none()

    image_url = None
    if image:
        # Esta rota não validava nada: aceitava qualquer arquivo, de qualquer
        # tamanho, e o mandava para o storage. É a única das cinco de upload
        # que recebe conteúdo de usuário final para um feed público.
        content, tipo_da_imagem = await read_validated_image(image)
        if content:
            from app.services.storage import storage

            # Sem `try` aqui, qualquer falha do storage — servidor recusando ou
            # servidor fora do ar — escapava como 500 cru, sem envelope e com a
            # mensagem do MinIO no corpo. É a rota de upload que recebe conteúdo
            # de usuário final.
            try:
                image_url = storage.upload_file(
                    content,
                    image.filename or "workout.jpg",
                    tipo_da_imagem,
                )
            except ERROS_DE_STORAGE as exc:
                raise storage_error("imagem do treino", exc) from exc

    if shared is None:
        shared = SharedWorkoutModel(
            id=f"shw_{uuid.uuid4().hex[:12]}",
            user_id=user.id,
            workout_session_id=workout_session_id,
            caption=caption,
            image_url=image_url,
        )
        session.add(shared)
    else:
        shared.caption = caption
        if image_url:
            shared.image_url = image_url
        shared.updated_at = utc_now_naive()

    await session.commit()
    await session.refresh(shared)

    return {
        "success": True,
        "data": {
            "shared_workout_id": shared.id,
            "workout_session_id": shared.workout_session_id,
            "caption": shared.caption,
            "image_url": shared.image_url,
            "likes_count": shared.likes_count,
        },
    }


@router.post("/social/workouts/{workout_session_id}/like")
async def like_shared_workout(
    workout_session_id: str,
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Like or unlike a shared workout by workout session id."""
    shared_result = await session.execute(
        select(SharedWorkoutModel).where(SharedWorkoutModel.workout_session_id == workout_session_id)
    )
    shared = shared_result.scalar_one_or_none()
    if shared is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Shared workout not found",
        )

    existing_like_result = await session.execute(
        select(SharedWorkoutLikeModel).where(
            SharedWorkoutLikeModel.shared_workout_id == shared.id,
            SharedWorkoutLikeModel.user_id == user.id,
        )
    )
    existing_like = existing_like_result.scalar_one_or_none()

    liked = False
    if existing_like is None:
        liked = True
        session.add(
            SharedWorkoutLikeModel(
                id=f"shl_{uuid.uuid4().hex[:12]}",
                shared_workout_id=shared.id,
                user_id=user.id,
            )
        )
        shared.likes_count += 1
    else:
        await session.delete(existing_like)
        shared.likes_count = max(0, shared.likes_count - 1)

    shared.updated_at = utc_now_naive()
    await session.commit()

    return {
        "success": True,
        "data": {
            "liked": liked,
            "likes_count": shared.likes_count,
        },
    }


@router.post("/social/follow/{target_user_id}")
async def follow_user(
    target_user_id: str,
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Follow or unfollow another user."""
    if target_user_id == user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot follow yourself",
        )

    target_result = await session.execute(select(UserModel).where(UserModel.id == target_user_id))
    target_user = target_result.scalar_one_or_none()
    if target_user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    follow_result = await session.execute(
        select(UserFollowModel).where(
            UserFollowModel.follower_user_id == user.id,
            UserFollowModel.followed_user_id == target_user_id,
        )
    )
    follow = follow_result.scalar_one_or_none()

    following = False
    if follow is None:
        following = True
        session.add(
            UserFollowModel(
                id=f"flw_{uuid.uuid4().hex[:12]}",
                follower_user_id=user.id,
                followed_user_id=target_user_id,
            )
        )
    else:
        await session.delete(follow)

    await session.commit()

    return {"success": True, "data": {"following": following}}


@router.get("/social/users/{target_user_id}")
async def get_social_user_profile(
    target_user_id: str,
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Get public social profile for a user."""
    target_result = await session.execute(select(UserModel).where(UserModel.id == target_user_id))
    target_user = target_result.scalar_one_or_none()
    if target_user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    followers = await session.execute(
        select(func.count(UserFollowModel.id)).where(UserFollowModel.followed_user_id == target_user_id)
    )
    following = await session.execute(
        select(func.count(UserFollowModel.id)).where(UserFollowModel.follower_user_id == target_user_id)
    )
    shared = await session.execute(
        select(func.count(SharedWorkoutModel.id)).where(SharedWorkoutModel.user_id == target_user_id)
    )

    is_following_result = await session.execute(
        select(UserFollowModel.id).where(
            UserFollowModel.follower_user_id == user.id,
            UserFollowModel.followed_user_id == target_user_id,
        )
    )
    is_following = is_following_result.scalar_one_or_none() is not None

    return {
        "success": True,
        "data": {
            "id": target_user.id,
            "name": target_user.name,
            "avatar_url": target_user.avatar_url,
            "followers_count": int(followers.scalar() or 0),
            "following_count": int(following.scalar() or 0),
            "shared_workouts_count": int(shared.scalar() or 0),
            "is_following": is_following,
        },
    }


def _pode_ver_template(template: CommunityTemplateModel, user_id: str) -> bool:
    """Visibilidade de um template da comunidade.

    A comunidade é pública: `API_PLAN.md` §7.2 não tem noção de escopo por
    academia, e a listagem entrega os templates de qualquer academia a quem
    passar o `gym_id`. O `gym_id` aqui é etiqueta de origem, não controle de
    acesso — clonar template de outra academia é comportamento coberto por
    teste desde antes.

    O que a moderação de fato restringe é o não aprovado. O autor enxerga o
    próprio mesmo pendente, senão não acompanharia o que publicou.
    """
    return template.approval_status == "approved" or template.author_user_id == user_id


def _serializar_template_comunidade(template: CommunityTemplateModel, author: UserModel | None) -> dict:
    return {
        "id": template.id,
        "name": template.name,
        "description": template.description,
        "workouts_count": template.workouts_count,
        "total_exercises": template.total_exercises,
        "illustration_image": template.illustration_image,
        "uses_count": template.uses_count,
        "rating": template.rating,
        "created_at": template.created_at.isoformat(),
        "author": {
            "id": author.id,
            "name": author.name,
            "avatar_url": author.avatar_url,
            "is_professional": template.is_professional,
        }
        if author is not None
        else None,
        "gym_id": template.gym_id,
        "source": template.source,
    }


@router.get("/community/templates")
async def list_community_templates(
    sort: str = Query("popular", pattern="^(popular|recent|trending)$"),
    scope: str = Query("all", pattern="^(all|global|gym)$"),
    gym_id: str | None = Query(default=None),
    limit: int = Query(20, ge=1, le=50),
    _: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """List published community templates."""
    query = select(CommunityTemplateModel, UserModel).join(
        UserModel, CommunityTemplateModel.author_user_id == UserModel.id
    )
    query = query.where(CommunityTemplateModel.approval_status == "approved")

    if scope == "global":
        query = query.where(CommunityTemplateModel.gym_id.is_(None))
    elif scope == "gym":
        if not gym_id:
            return {"success": True, "data": []}
        query = query.where(CommunityTemplateModel.gym_id == gym_id)
    else:
        if gym_id:
            query = query.where((CommunityTemplateModel.gym_id.is_(None)) | (CommunityTemplateModel.gym_id == gym_id))
        else:
            query = query.where(CommunityTemplateModel.gym_id.is_(None))

    if sort == "recent":
        query = query.order_by(CommunityTemplateModel.created_at.desc())
    elif sort == "trending":
        query = query.order_by(
            CommunityTemplateModel.uses_count.desc(),
            CommunityTemplateModel.updated_at.desc(),
        )
    else:
        query = query.order_by(
            CommunityTemplateModel.uses_count.desc(),
            CommunityTemplateModel.rating.desc(),
        )

    rows = (await session.execute(query.limit(limit))).all()

    return {
        "success": True,
        "data": [_serializar_template_comunidade(template, author) for template, author in rows],
    }


@router.post("/community/templates")
async def publish_community_template(
    data: PublishCommunityTemplateRequest,
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Submit template to catalog (pending approval)."""
    template = CommunityTemplateModel(
        id=f"ctpl_{uuid.uuid4().hex[:12]}",
        author_user_id=user.id,
        name=data.name.strip(),
        description=data.description.strip() if data.description else None,
        illustration_image=data.illustration_image,
        workouts_count=data.workouts_count,
        total_exercises=data.total_exercises,
        payload_json=json.dumps(data.payload or {}, ensure_ascii=False),
        source="direct",
        approval_status="pending",
    )
    session.add(template)
    await session.commit()
    await session.refresh(template)

    return {
        "success": True,
        "data": {
            "id": template.id,
            "name": template.name,
            "approval_status": template.approval_status,
        },
    }


@router.get("/community/templates/{template_id}")
async def get_community_template(
    template_id: str,
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Detalhe de um template da comunidade, com os exercícios.

    `API_PLAN.md` §7.2 especifica esta rota e ela não existia — dava para
    listar, publicar e clonar, mas não para ver o conteúdo antes de clonar.
    """
    linha = (
        await session.execute(
            select(CommunityTemplateModel, UserModel)
            .join(UserModel, CommunityTemplateModel.author_user_id == UserModel.id, isouter=True)
            .where(CommunityTemplateModel.id == template_id)
        )
    ).first()
    if linha is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Template not found")

    template, author = linha
    # 404 e não 403: responder 403 confirmaria que o id existe, o que já é
    # informação sobre o acervo de outra academia.
    if not _pode_ver_template(template, user.id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Template not found")

    payload = _safe_json_load(template.payload_json)
    exercicios = payload.get("exercises") if isinstance(payload.get("exercises"), list) else []

    return {
        "success": True,
        "data": {
            **_serializar_template_comunidade(template, author),
            "category": payload.get("category"),
            "intensity": payload.get("intensity"),
            "exercises": exercicios,
            "approval_status": template.approval_status,
        },
    }


@router.post("/community/templates/{template_id}/clone")
async def clone_community_template(
    template_id: str,
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Clone an approved community template to user's workout templates."""
    template_result = await session.execute(
        select(CommunityTemplateModel).where(CommunityTemplateModel.id == template_id)
    )
    template = template_result.scalar_one_or_none()
    if template is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Template not found",
        )
    if template.approval_status != "approved":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Template is not approved",
        )

    payload = _safe_json_load(template.payload_json)

    workout_template = WorkoutTemplateModel(
        id=f"tpl_{uuid.uuid4().hex[:8]}",
        user_id=user.id,
        name=template.name,
        description=template.description,
        category=str(payload.get("category") or "Hipertrofia"),
        intensity=str(payload.get("intensity") or "Intermediário"),
        illustration_image=(
            str(payload.get("illustration_image")) if payload.get("illustration_image") else template.illustration_image
        ),
    )
    session.add(workout_template)
    await session.flush()

    exercise_rows: list[dict] = []
    if isinstance(payload.get("exercises"), list):
        for idx, raw in enumerate(payload["exercises"]):
            if isinstance(raw, dict):
                exercise_rows.append(
                    {
                        "exercise_id": raw.get("exercise_id"),
                        "order_index": raw.get("order_index", idx),
                        "default_weight": raw.get("default_weight"),
                        "default_reps": raw.get("default_reps"),
                        "default_sets": raw.get("default_sets"),
                    }
                )
    elif isinstance(payload.get("blocks"), list):
        idx = 0
        for block in payload["blocks"]:
            if not isinstance(block, dict):
                continue
            for ex_id in block.get("exercises", []):
                if isinstance(ex_id, str) and ex_id.startswith("ex_"):
                    exercise_rows.append({"exercise_id": ex_id, "order_index": idx})
                    idx += 1

    for row in exercise_rows:
        ex_id = row.get("exercise_id")
        if not ex_id:
            continue
        session.add(
            WorkoutTemplateExerciseModel(
                id=f"tplex_{uuid.uuid4().hex[:8]}",
                template_id=workout_template.id,
                exercise_id=str(ex_id),
                order_index=int(row.get("order_index", 0)),
                default_weight=row.get("default_weight"),
                default_reps=row.get("default_reps"),
                default_sets=row.get("default_sets"),
            )
        )

    template.uses_count += 1
    template.updated_at = utc_now_naive()
    await session.commit()

    return {
        "success": True,
        "data": {
            "template_id": template.id,
            "cloned_workout_template_id": workout_template.id,
            "name": template.name,
            "description": template.description,
            "illustration_image": template.illustration_image,
            "workouts_count": template.workouts_count,
            "total_exercises": template.total_exercises,
            "payload": payload,
        },
    }
