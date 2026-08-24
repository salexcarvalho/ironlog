"""IronLog API — White-label router for gym branding."""

import re
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.datetime_utils import utc_now_naive
from app.core.dependencies import get_current_user
from app.models.gym import GymMembershipModel, GymModel
from app.models.user import UserModel
from app.models.whitelabel import GymBrandingModel

router = APIRouter()

_HEX_COLOR_REGEX = re.compile(r"^#[0-9A-Fa-f]{6}$")


class UpsertGymBrandingRequest(BaseModel):
    gym_name: str = Field(min_length=2, max_length=120)
    gym_slug: str = Field(min_length=2, max_length=80)
    app_name: str = Field(min_length=2, max_length=120)
    primary_color_hex: str = Field(default="#FF6B35", min_length=7, max_length=7)
    secondary_color_hex: str = Field(default="#0B1220", min_length=7, max_length=7)
    logo_url: str | None = Field(default=None, max_length=300)
    support_url: str | None = Field(default=None, max_length=300)
    onboarding_message: str | None = Field(default=None, max_length=400)
    is_active: bool = True


class CurrentBrandingResponse(BaseModel):
    gym_id: str | None = None
    gym_slug: str | None = None
    gym_name: str | None = None
    app_name: str
    primary_color_hex: str
    secondary_color_hex: str
    logo_url: str | None = None
    dashboard_logo_url: str | None = None
    dashboard_logo_2x_url: str | None = None
    favicon_url: str | None = None
    app_logo_url: str | None = None
    app_logo_2x_url: str | None = None
    app_icon_1024_url: str | None = None
    app_icon_192_url: str | None = None
    app_icon_512_url: str | None = None
    app_adaptive_bg_url: str | None = None
    app_adaptive_fg_url: str | None = None
    brand_version: str | None = None
    support_url: str | None = None
    onboarding_message: str | None = None


def _normalize_slug(raw: str) -> str:
    value = re.sub(r"[^a-z0-9-]", "-", raw.strip().lower())
    value = re.sub(r"-{2,}", "-", value).strip("-")
    return value


def _validate_hex(value: str, field_name: str) -> str:
    if not _HEX_COLOR_REGEX.fullmatch(value):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid {field_name}. Use #RRGGBB format.",
        )
    return value.upper()


def _serialize_branding(branding: GymBrandingModel) -> dict:
    return {
        "id": branding.id,
        "owner_user_id": branding.owner_user_id,
        "gym_name": branding.gym_name,
        "gym_slug": branding.gym_slug,
        "app_name": branding.app_name,
        "primary_color_hex": branding.primary_color_hex,
        "secondary_color_hex": branding.secondary_color_hex,
        "logo_url": branding.logo_url,
        "support_url": branding.support_url,
        "onboarding_message": branding.onboarding_message,
        "is_active": branding.is_active,
        "created_at": branding.created_at.isoformat(),
        "updated_at": branding.updated_at.isoformat(),
    }


@router.get("/branding/current", response_model=CurrentBrandingResponse)
async def get_current_branding(
    request: Request,
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Resolve branding for current user context (tenant-aware when possible)."""
    requested_gym_id = request.headers.get("X-Gym-Id")

    memberships = (
        await session.execute(
            select(GymMembershipModel, GymModel)
            .join(GymModel, GymMembershipModel.gym_id == GymModel.id)
            .where(
                GymMembershipModel.user_id == user.id,
                GymMembershipModel.is_active.is_(True),
                GymModel.status == "active",
            )
            .order_by(GymMembershipModel.created_at.asc())
        )
    ).all()

    selected_membership = None
    selected_gym = None
    if requested_gym_id:
        for membership, gym in memberships:
            if membership.gym_id == requested_gym_id:
                selected_membership = membership
                selected_gym = gym
                break
    if selected_gym is None and memberships:
        selected_membership, selected_gym = memberships[0]

    if selected_gym is None:
        return CurrentBrandingResponse(
            app_name="IronLog",
            primary_color_hex="#FF6B35",
            secondary_color_hex="#0B1220",
            brand_version="v1",
        )

    branding = (
        await session.execute(
            select(GymBrandingModel).where(
                GymBrandingModel.gym_slug == selected_gym.slug,
                GymBrandingModel.is_active.is_(True),
            )
        )
    ).scalar_one_or_none()

    if branding is None:
        return CurrentBrandingResponse(
            gym_id=selected_gym.id,
            gym_slug=selected_gym.slug,
            gym_name=selected_gym.name,
            app_name=selected_gym.name,
            primary_color_hex="#FF6B35",
            secondary_color_hex="#0B1220",
            brand_version="v1",
        )

    return CurrentBrandingResponse(
        gym_id=selected_membership.gym_id if selected_membership else selected_gym.id,
        gym_slug=branding.gym_slug,
        gym_name=branding.gym_name,
        app_name=branding.app_name,
        primary_color_hex=branding.primary_color_hex,
        secondary_color_hex=branding.secondary_color_hex,
        logo_url=branding.logo_url,
        dashboard_logo_url=branding.dashboard_logo_url,
        dashboard_logo_2x_url=branding.dashboard_logo_2x_url,
        favicon_url=branding.favicon_url,
        app_logo_url=branding.app_logo_url,
        app_logo_2x_url=branding.app_logo_2x_url,
        app_icon_1024_url=branding.app_icon_1024_url,
        app_icon_192_url=branding.app_icon_192_url,
        app_icon_512_url=branding.app_icon_512_url,
        app_adaptive_bg_url=branding.app_adaptive_bg_url,
        app_adaptive_fg_url=branding.app_adaptive_fg_url,
        brand_version=branding.brand_version,
        support_url=branding.support_url,
        onboarding_message=branding.onboarding_message,
    )


@router.get("/whitelabel/config/me")
async def get_my_whitelabel_config(
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    branding = (
        (
            await session.execute(
                select(GymBrandingModel)
                .where(GymBrandingModel.owner_user_id == user.id)
                .order_by(GymBrandingModel.created_at)
            )
        )
        .scalars()
        .first()
    )
    return {
        "success": True,
        "data": _serialize_branding(branding) if branding else None,
    }


@router.post("/whitelabel/config/me")
async def upsert_my_whitelabel_config(
    payload: UpsertGymBrandingRequest,
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    normalized_slug = _normalize_slug(payload.gym_slug)
    if len(normalized_slug) < 2:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="gym_slug is invalid after normalization",
        )

    primary = _validate_hex(payload.primary_color_hex.strip(), "primary_color_hex")
    secondary = _validate_hex(
        payload.secondary_color_hex.strip(),
        "secondary_color_hex",
    )

    slug_owner = (
        await session.execute(select(GymBrandingModel).where(GymBrandingModel.gym_slug == normalized_slug))
    ).scalar_one_or_none()
    if slug_owner is not None and slug_owner.owner_user_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="gym_slug already in use",
        )

    branding = (
        (
            await session.execute(
                select(GymBrandingModel)
                .where(GymBrandingModel.owner_user_id == user.id)
                .order_by(GymBrandingModel.created_at)
            )
        )
        .scalars()
        .first()
    )

    if branding is None:
        branding = GymBrandingModel(
            id=f"gym_{uuid.uuid4().hex[:12]}",
            owner_user_id=user.id,
            gym_name=payload.gym_name.strip(),
            gym_slug=normalized_slug,
            app_name=payload.app_name.strip(),
            primary_color_hex=primary,
            secondary_color_hex=secondary,
            logo_url=payload.logo_url.strip() if payload.logo_url else None,
            support_url=payload.support_url.strip() if payload.support_url else None,
            onboarding_message=payload.onboarding_message.strip() if payload.onboarding_message else None,
            is_active=payload.is_active,
        )
        session.add(branding)
    else:
        branding.gym_name = payload.gym_name.strip()
        branding.gym_slug = normalized_slug
        branding.app_name = payload.app_name.strip()
        branding.primary_color_hex = primary
        branding.secondary_color_hex = secondary
        branding.logo_url = payload.logo_url.strip() if payload.logo_url else None
        branding.support_url = payload.support_url.strip() if payload.support_url else None
        branding.onboarding_message = payload.onboarding_message.strip() if payload.onboarding_message else None
        branding.is_active = payload.is_active
        branding.updated_at = utc_now_naive()

    await session.commit()
    await session.refresh(branding)
    return {"success": True, "data": _serialize_branding(branding)}


@router.get("/whitelabel/config/{gym_slug}")
async def get_whitelabel_config_by_slug(
    gym_slug: str,
    session: AsyncSession = Depends(get_session),
):
    slug = _normalize_slug(gym_slug)
    branding = (
        await session.execute(
            select(GymBrandingModel).where(
                GymBrandingModel.gym_slug == slug,
                GymBrandingModel.is_active.is_(True),
            )
        )
    ).scalar_one_or_none()
    if branding is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Gym branding not found",
        )
    return {"success": True, "data": _serialize_branding(branding)}
