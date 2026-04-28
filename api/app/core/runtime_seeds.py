"""Automatic runtime seeds (idempotent) for management baseline data."""

from __future__ import annotations

import re
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.core.config import settings
from app.core.database import async_session_factory, seed_global_community_templates
from app.core.logger import logger
from app.core.seed_permissions import DEFAULT_PERMISSIONS
from app.core.seed_workout_templates import seed_workout_templates_catalog
from app.models.exercise import ExerciseModel
from app.models.gym import GymMembershipModel, GymModel, PermissionModel
from app.models.user import UserModel
from app.models.whitelabel import GymBrandingModel
from app.services.auth_service import hash_password


def _permission_id(role: str, resource: str, action: str) -> str:
    return f"perm_{role}_{resource}_{action}".replace("-", "_")


def _safe_slug(value: str) -> str:
    slug = re.sub(r"[^a-z0-9-]+", "-", value.strip().lower())
    slug = re.sub(r"-{2,}", "-", slug).strip("-")
    return slug or "ironlog-hq"


async def seed_default_permissions() -> tuple[int, int]:
    """Ensure RBAC default permissions exist."""
    inserted = 0
    skipped = 0
    async with async_session_factory() as session:
        existing_result = await session.execute(
            select(PermissionModel.role, PermissionModel.resource, PermissionModel.action)
        )
        existing_keys = set(existing_result.all())

        for role, resource, action in DEFAULT_PERMISSIONS:
            key = (role, resource, action)
            if key in existing_keys:
                skipped += 1
                continue

            session.add(
                PermissionModel(
                    id=_permission_id(role, resource, action),
                    role=role,
                    resource=resource,
                    action=action,
                )
            )
            existing_keys.add(key)
            inserted += 1

        if inserted > 0:
            try:
                await session.commit()
            except IntegrityError:
                # Concurrent startup / repeated seed in parallel workers.
                await session.rollback()
        else:
            await session.rollback()
    return inserted, skipped


async def seed_default_dashboard_admin() -> dict[str, str]:
    """Ensure baseline gym + owner user + membership exist for management dashboard."""
    gym_slug = _safe_slug(settings.seed_dashboard_gym_slug)
    gym_name = settings.seed_dashboard_gym_name.strip() or "IronLog HQ"
    admin_name = settings.seed_dashboard_admin_name.strip() or "Admin Geral"
    admin_email = settings.seed_dashboard_admin_email.strip().lower()
    admin_password = settings.seed_dashboard_admin_password

    async with async_session_factory() as session:
        gym_result = await session.execute(select(GymModel).where(GymModel.slug == gym_slug))
        gym = gym_result.scalar_one_or_none()
        if gym is None:
            gym = GymModel(
                id=f"gym_seed_{gym_slug}",
                name=gym_name,
                slug=gym_slug,
            )
            session.add(gym)
            await session.flush()

        user_result = await session.execute(select(UserModel).where(UserModel.email == admin_email))
        admin_user = user_result.scalar_one_or_none()
        if admin_user is None:
            admin_user = UserModel(
                id=f"usr_seed_admin_{gym_slug}",
                name=admin_name,
                email=admin_email,
                password_hash=hash_password(admin_password),
            )
            session.add(admin_user)
            await session.flush()

        membership_result = await session.execute(
            select(GymMembershipModel).where(
                GymMembershipModel.user_id == admin_user.id,
                GymMembershipModel.gym_id == gym.id,
                GymMembershipModel.role == "owner",
            )
        )
        membership = membership_result.scalar_one_or_none()
        if membership is None:
            session.add(
                GymMembershipModel(
                    id=f"gm_seed_owner_{admin_user.id}_{gym.id}",
                    user_id=admin_user.id,
                    gym_id=gym.id,
                    role="owner",
                    is_active=True,
                )
            )

        try:
            await session.commit()
        except IntegrityError:
            # Concurrent startup / repeated seed in parallel workers.
            await session.rollback()

    return {"gym_slug": gym_slug, "admin_email": admin_email}


async def seed_sonderclub() -> dict[str, str]:
    """Ensure SonderClub white-label gym, owner user, and branding exist (idempotent)."""
    gym_slug = settings.seed_sonderclub_gym_slug.strip() or "sonderclub"
    gym_name = settings.seed_sonderclub_gym_name.strip() or "SonderClub"
    admin_name = settings.seed_sonderclub_admin_name.strip() or "Admin SonderClub"
    admin_email = settings.seed_sonderclub_admin_email.strip().lower()
    admin_password = settings.seed_sonderclub_admin_password
    app_name = settings.seed_sonderclub_app_name.strip() or "SonderClub Training"
    primary_color = settings.seed_sonderclub_primary_color.strip() or "#1A1A2E"
    secondary_color = settings.seed_sonderclub_secondary_color.strip() or "#E94560"

    async with async_session_factory() as session:
        # Gym
        gym_result = await session.execute(select(GymModel).where(GymModel.slug == gym_slug))
        gym = gym_result.scalar_one_or_none()
        if gym is None:
            gym = GymModel(
                id=f"gym_seed_{gym_slug}",
                name=gym_name,
                slug=gym_slug,
            )
            session.add(gym)
            await session.flush()

        # Admin user
        user_result = await session.execute(select(UserModel).where(UserModel.email == admin_email))
        admin_user = user_result.scalar_one_or_none()
        if admin_user is None:
            admin_user = UserModel(
                id=f"usr_seed_admin_{gym_slug}",
                name=admin_name,
                email=admin_email,
                password_hash=hash_password(admin_password),
            )
            session.add(admin_user)
            await session.flush()

        # Membership
        membership_result = await session.execute(
            select(GymMembershipModel).where(
                GymMembershipModel.user_id == admin_user.id,
                GymMembershipModel.gym_id == gym.id,
                GymMembershipModel.role == "owner",
            )
        )
        if membership_result.scalar_one_or_none() is None:
            session.add(
                GymMembershipModel(
                    id=f"gm_seed_owner_{admin_user.id}_{gym.id}",
                    user_id=admin_user.id,
                    gym_id=gym.id,
                    role="owner",
                    is_active=True,
                )
            )

        # White-label branding
        branding_result = await session.execute(
            select(GymBrandingModel).where(GymBrandingModel.gym_slug == gym_slug)
        )
        if branding_result.scalar_one_or_none() is None:
            session.add(
                GymBrandingModel(
                    id=f"brand_seed_{gym_slug}",
                    owner_user_id=admin_user.id,
                    gym_name=gym_name,
                    gym_slug=gym_slug,
                    app_name=app_name,
                    primary_color_hex=primary_color,
                    secondary_color_hex=secondary_color,
                    support_url=settings.seed_sonderclub_support_url,
                    onboarding_message=settings.seed_sonderclub_onboarding_message,
                    is_active=True,
                )
            )

        try:
            await session.commit()
        except IntegrityError:
            await session.rollback()

    return {"gym_slug": gym_slug, "admin_email": admin_email}


async def _count_missing_exercise_descriptions() -> int:
    async with async_session_factory() as session:
        result = await session.execute(
            select(func.count())
            .select_from(ExerciseModel)
            .where(
                (ExerciseModel.description.is_(None))
                | (ExerciseModel.description == "")
            )
        )
        return int(result.scalar_one() or 0)


async def _count_exercises_without_remote_image() -> int:
    async with async_session_factory() as session:
        result = await session.execute(
            select(func.count())
            .select_from(ExerciseModel)
            .where(
                (ExerciseModel.image_asset.is_(None))
                | (ExerciseModel.image_asset == "")
                | (ExerciseModel.image_asset.like("assets/%"))
            )
        )
        return int(result.scalar_one() or 0)


async def _count_exercises_with_remote_image() -> int:
    async with async_session_factory() as session:
        result = await session.execute(
            select(func.count())
            .select_from(ExerciseModel)
            .where(
                (ExerciseModel.image_asset.like("http://%"))
                | (ExerciseModel.image_asset.like("https://%"))
            )
        )
        return int(result.scalar_one() or 0)


async def run_runtime_seeds() -> None:
    """Run all configured runtime seeds in deterministic order."""
    if not settings.seed_auto_enabled:
        return

    await seed_default_permissions()
    if settings.seed_dashboard_enabled:
        await seed_default_dashboard_admin()
        await seed_global_community_templates()

    if settings.seed_sonderclub_enabled:
        await seed_sonderclub()

    await seed_workout_templates_catalog()

    missing_descriptions = await _count_missing_exercise_descriptions()
    if missing_descriptions > 0:
        try:
            from scripts.seed_exercise_descriptions import seed_descriptions

            await seed_descriptions()
        except Exception as exc:
            logger.warning("Exercise description seed skipped due to error: %s", exc)

    missing_remote_images = await _count_exercises_without_remote_image()
    if missing_remote_images > 0:
        existing_remote_images = await _count_exercises_with_remote_image()
        if existing_remote_images == 0:
            assets_dir = Path(__file__).resolve().parents[2] / "assets" / "exercises"
            try:
                from scripts.seed_exercises_images import seed_images

                await seed_images(
                    assets_dir=assets_dir,
                    dry_run=False,
                    force=True,
                )
            except Exception as exc:
                # Runtime boot should continue even if MinIO or image assets are unavailable.
                logger.warning("Exercise image seed skipped due to error: %s", exc)
