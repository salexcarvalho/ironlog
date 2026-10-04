"""Management router — whitelabel."""

import uuid
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.dependencies import get_current_user
from app.core.tenant import (
    TenantContext,
    require_branding_read,
    require_branding_write,
    require_premium_read,
    require_referrals_read,
)
from app.models.gym import GymMembershipModel
from app.models.referral import ReferralClaimModel, ReferralCodeModel
from app.models.user import UserModel
from app.routers.management._common import HEX_COLOR_REGEX

router = APIRouter()


# S10: WHITE-LABEL + REFERRALS + PREMIUM
# =============================================================================


def _normalize_hex_color(value: str | None, *, field_name: str) -> str | None:
    if value is None:
        return None
    normalized = value.strip().upper()
    if not HEX_COLOR_REGEX.fullmatch(normalized):
        raise HTTPException(status_code=422, detail=f"Invalid {field_name}. Use #RRGGBB.")
    return normalized


def _normalize_http_url(value: str | None, *, field_name: str) -> str | None:
    if value is None:
        return None
    normalized = value.strip()
    if not normalized:
        return None
    parsed = urlparse(normalized)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise HTTPException(status_code=422, detail=f"Invalid {field_name}. Use http/https URL.")
    return normalized


# ── DEPRECATED: White-label branding endpoints ──────────────
# These endpoints are superseded by the new branding router
# (app/routers/branding.py) which provides extended functionality:
#   GET    /management/branding
#   PATCH  /management/branding
#   POST   /management/branding/dashboard-logo
#   POST   /management/branding/app-logo
#   POST   /management/branding/app-icons
#   POST   /management/branding/favicon
#   DELETE /management/branding/reset-assets
#   GET    /branding/public/{gym_slug}
#
# Kept for backward compatibility with existing clients.
# Migrate to the new /management/branding endpoints.
# ─────────────────────────────────────────────────────────────


class BrandingResponse(BaseModel):
    gym_name: str
    app_name: str
    primary_color_hex: str
    secondary_color_hex: str
    logo_url: str | None
    support_url: str | None
    onboarding_message: str | None


class BrandingUpdate(BaseModel):
    app_name: str | None = None
    primary_color_hex: str | None = None
    secondary_color_hex: str | None = None
    logo_url: str | None = None
    support_url: str | None = None
    onboarding_message: str | None = None


@router.get("/management/whitelabel", response_model=BrandingResponse | None)
async def get_whitelabel(
    tenant_ctx: TenantContext = Depends(require_branding_read),
    session: AsyncSession = Depends(get_session),
):
    """Get white-label branding for this gym."""
    from app.models.whitelabel import GymBrandingModel

    result = await session.execute(select(GymBrandingModel).where(GymBrandingModel.gym_slug == tenant_ctx.gym.slug))
    branding = result.scalar_one_or_none()

    if not branding:
        return None

    return BrandingResponse(
        gym_name=branding.gym_name,
        app_name=branding.app_name,
        primary_color_hex=branding.primary_color_hex,
        secondary_color_hex=branding.secondary_color_hex,
        logo_url=branding.logo_url,
        support_url=branding.support_url,
        onboarding_message=branding.onboarding_message,
    )


@router.patch("/management/whitelabel", response_model=BrandingResponse)
async def update_whitelabel(
    body: BrandingUpdate,
    tenant_ctx: TenantContext = Depends(require_branding_write),
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Update white-label branding."""
    from app.models.whitelabel import GymBrandingModel

    result = await session.execute(select(GymBrandingModel).where(GymBrandingModel.gym_slug == tenant_ctx.gym.slug))
    branding = result.scalar_one_or_none()

    primary_color = _normalize_hex_color(
        body.primary_color_hex,
        field_name="primary_color_hex",
    )
    secondary_color = _normalize_hex_color(
        body.secondary_color_hex,
        field_name="secondary_color_hex",
    )
    logo_url = _normalize_http_url(body.logo_url, field_name="logo_url")
    support_url = _normalize_http_url(body.support_url, field_name="support_url")
    app_name = body.app_name.strip() if body.app_name is not None else None
    onboarding_message = body.onboarding_message.strip() if body.onboarding_message is not None else None

    if branding:
        if app_name is not None and app_name:
            branding.app_name = app_name
        if primary_color is not None:
            branding.primary_color_hex = primary_color
        if secondary_color is not None:
            branding.secondary_color_hex = secondary_color
        if body.logo_url is not None:
            branding.logo_url = logo_url
        if body.support_url is not None:
            branding.support_url = support_url
        if body.onboarding_message is not None:
            branding.onboarding_message = onboarding_message
        branding.updated_at = datetime.utcnow()
    else:
        branding = GymBrandingModel(
            id=f"brand_{uuid.uuid4().hex[:8]}",
            owner_user_id=user.id,
            gym_name=tenant_ctx.gym.name,
            gym_slug=tenant_ctx.gym.slug,
            app_name=app_name or tenant_ctx.gym.name,
            primary_color_hex=primary_color or "#FF6B35",
            secondary_color_hex=secondary_color or "#0B1220",
            logo_url=logo_url,
            support_url=support_url,
            onboarding_message=onboarding_message,
        )
        session.add(branding)

    await session.commit()
    await session.refresh(branding)

    return BrandingResponse(
        gym_name=branding.gym_name,
        app_name=branding.app_name,
        primary_color_hex=branding.primary_color_hex,
        secondary_color_hex=branding.secondary_color_hex,
        logo_url=branding.logo_url,
        support_url=branding.support_url,
        onboarding_message=branding.onboarding_message,
    )


@router.post("/management/whitelabel/logo", response_model=BrandingResponse)
async def upload_whitelabel_logo(
    logo: UploadFile = File(...),
    tenant_ctx: TenantContext = Depends(require_branding_write),
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Upload gym logo.  Accepts image/jpeg, image/png, image/webp (max 5 MB)."""
    from app.models.whitelabel import GymBrandingModel
    from app.services.storage import storage as _storage

    max_size = 5 * 1024 * 1024  # 5 MB
    allowed_types = {"image/jpeg", "image/png", "image/webp"}

    if logo.content_type not in allowed_types:
        raise HTTPException(status_code=400, detail="Tipo de arquivo inválido. Use JPEG, PNG ou WebP.")

    file_bytes = await logo.read()
    if len(file_bytes) > max_size:
        raise HTTPException(status_code=413, detail="Arquivo muito grande. Máximo: 5 MB.")

    # Upload ao MinIO com prefixo de logos
    object_name = f"logos/{tenant_ctx.gym_id}/{uuid.uuid4().hex}{Path(logo.filename or 'logo').suffix or '.jpg'}"
    from minio.error import S3Error

    try:
        logo_url = _storage.upload_to(object_name, file_bytes, logo.content_type or "image/jpeg")
    except S3Error as exc:
        raise HTTPException(status_code=500, detail=f"Erro ao salvar logo: {exc}")

    # Persiste no banco
    result = await session.execute(select(GymBrandingModel).where(GymBrandingModel.gym_slug == tenant_ctx.gym.slug))
    branding = result.scalar_one_or_none()

    if branding:
        branding.logo_url = logo_url
        branding.updated_at = datetime.utcnow()
    else:
        branding = GymBrandingModel(
            id=f"brand_{uuid.uuid4().hex[:8]}",
            owner_user_id=user.id,
            gym_name=tenant_ctx.gym.name,
            gym_slug=tenant_ctx.gym.slug,
            app_name=tenant_ctx.gym.name,
            logo_url=logo_url,
        )
        session.add(branding)

    await session.commit()
    await session.refresh(branding)

    return BrandingResponse(
        gym_name=branding.gym_name,
        app_name=branding.app_name,
        primary_color_hex=branding.primary_color_hex,
        secondary_color_hex=branding.secondary_color_hex,
        logo_url=branding.logo_url,
        support_url=branding.support_url,
        onboarding_message=branding.onboarding_message,
    )


@router.get("/management/referrals/stats")
async def get_referral_stats(
    tenant_ctx: TenantContext = Depends(require_referrals_read),
    session: AsyncSession = Depends(get_session),
):
    """Get referral program stats for the gym."""

    # Count active codes for gym members
    user_ids_result = await session.execute(
        select(GymMembershipModel.user_id).where(GymMembershipModel.gym_id == tenant_ctx.gym_id)
    )
    user_ids = [r[0] for r in user_ids_result.all()]

    if not user_ids:
        return {"total_codes": 0, "total_claims": 0, "total_rewards": 0}

    codes_result = await session.execute(
        select(func.count()).select_from(ReferralCodeModel).where(ReferralCodeModel.user_id.in_(user_ids))
    )
    total_codes = codes_result.scalar() or 0

    claims_result = await session.execute(
        select(func.count())
        .select_from(ReferralClaimModel)
        .join(ReferralCodeModel, ReferralClaimModel.code_id == ReferralCodeModel.id)
        .where(ReferralCodeModel.user_id.in_(user_ids))
    )
    total_claims = claims_result.scalar() or 0

    return {"total_codes": total_codes, "total_claims": total_claims, "total_rewards": total_claims}


@router.get("/management/premium/stats")
async def get_premium_stats(
    tenant_ctx: TenantContext = Depends(require_premium_read),
    session: AsyncSession = Depends(get_session),
):
    """Get premium subscription stats for the gym."""
    user_ids_result = await session.execute(
        select(GymMembershipModel.user_id).where(GymMembershipModel.gym_id == tenant_ctx.gym_id)
    )
    user_ids = [r[0] for r in user_ids_result.all()]

    if not user_ids:
        return {"total_premium": 0, "expired": 0, "active": 0}

    premium_result = await session.execute(
        select(func.count())
        .select_from(UserModel)
        .where(UserModel.id.in_(user_ids))
        .where(UserModel.is_premium == True)
    )
    total_premium = premium_result.scalar() or 0

    return {"total_premium": total_premium, "expired": 0, "active": total_premium}


# =============================================================================
