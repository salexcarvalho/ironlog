"""IronLog API — User profile router with real stats."""

from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.datetime_utils import utc_now_naive
from app.core.dependencies import get_current_user
from app.models.profile import UpdateProfileRequest, UserProfileResponse, UserStatsResponse
from app.models.user import UserModel
from app.models.user_level import UserLevelModel
from app.models.user_streak import UserStreakModel
from app.models.workout import WorkoutSessionModel

router = APIRouter()


@router.get("/me", response_model=UserProfileResponse)
async def get_profile(
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Get current user profile with real stats."""
    # Query real stats from database
    workout_count = await session.execute(
        select(func.count(WorkoutSessionModel.id)).where(WorkoutSessionModel.user_id == user.id)
    )
    total_workouts = workout_count.scalar() or 0

    # Estes números eram constantes: nível 1, 0 de XP e 0 de sequência para
    # todo mundo, com um TODO no lugar da consulta. As tabelas existiam —
    # `user_levels` nunca era escrita por ninguém e `user_streaks` nem
    # existia. O sync agora as popula (ver `_process_gamification_op`), então
    # a tela de perfil passa a mostrar a progressão real.
    level_result = await session.execute(select(UserLevelModel).where(UserLevelModel.user_id == user.id))
    user_level = level_result.scalar_one_or_none()

    streak_result = await session.execute(select(UserStreakModel).where(UserStreakModel.user_id == user.id))
    user_streak = streak_result.scalar_one_or_none()

    stats = UserStatsResponse(
        total_workouts=total_workouts,
        current_streak=user_streak.current_streak if user_streak else 0,
        longest_streak=user_streak.longest_streak if user_streak else 0,
        level=user_level.level if user_level else 1,
        xp=user_level.xp if user_level else 0,
        # Conta nova ainda não sincronizou nada; "Iniciante" é o rótulo certo.
        level_title=(user_level.title if user_level and user_level.title else "Iniciante"),
    )

    return UserProfileResponse(
        id=user.id,
        name=user.name,
        email=user.email,
        avatar_url=user.avatar_url,
        weekly_goal=user.weekly_goal,
        unit_system=user.unit_system,
        is_premium=user.is_premium,
        premium_expires_at=user.premium_expires_at.isoformat() if user.premium_expires_at else None,
        yearly_goal=user.yearly_goal,
        body_weight_kg=user.body_weight_kg,
        stats=stats,
        created_at=user.created_at.isoformat(),
    )


@router.patch("/me", response_model=UserProfileResponse)
async def update_profile(
    data: UpdateProfileRequest,
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Update current user profile with auto-updated timestamp."""
    if data.name is not None:
        user.name = data.name
    if data.weekly_goal is not None:
        user.weekly_goal = data.weekly_goal
    if data.unit_system is not None:
        user.unit_system = data.unit_system
    if data.yearly_goal is not None:
        user.yearly_goal = data.yearly_goal
    if data.body_weight_kg is not None:
        user.body_weight_kg = data.body_weight_kg

    user.updated_at = utc_now_naive()

    session.add(user)
    await session.commit()
    await session.refresh(user)

    return await get_profile(user=user, session=session)


@router.post("/me/avatar")
async def upload_avatar(
    avatar: UploadFile = File(...),
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Upload user avatar to MinIO and update profile."""
    from minio.error import S3Error

    from app.services.storage import storage as _storage

    max_size = 5 * 1024 * 1024  # 5 MB
    allowed_types = {"image/jpeg", "image/png", "image/webp"}

    if avatar.content_type not in allowed_types:
        # Fallback pela extensão, como `branding._validate_file` já fazia:
        # navegador e cliente HTTP mandam `application/octet-stream` com
        # frequência, e recusar um PNG legítimo por causa do cabeçalho mostrava
        # "tipo de arquivo inválido" para um arquivo que é válido. As duas
        # rotas de upload de imagem tratavam o mesmo caso de formas opostas.
        ext = Path(avatar.filename or "").suffix.lower()
        tipo_por_extensao = {
            ".png": "image/png",
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".webp": "image/webp",
        }
        if tipo_por_extensao.get(ext) not in allowed_types:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Tipo de arquivo inválido. Use JPEG, PNG ou WebP.",
            )

    file_bytes = await avatar.read()
    if len(file_bytes) > max_size:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Arquivo muito grande. Máximo: 5 MB.",
        )

    suffix = Path(avatar.filename or "avatar").suffix or ".png"
    object_name = f"avatars/{user.id}{suffix}"

    try:
        avatar_url = _storage.upload_to(object_name, file_bytes, avatar.content_type or "image/png")
    except S3Error as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro ao salvar avatar: {exc}",
        ) from exc

    # Update user record
    user.avatar_url = avatar_url
    user.updated_at = utc_now_naive()
    session.add(user)
    await session.commit()
    await session.refresh(user)

    return {"success": True, "data": {"avatar_url": avatar_url}}
