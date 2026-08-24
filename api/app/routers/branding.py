"""IronLog API — Branding router (extended white-label with asset uploads).

Handles:
- GET/PATCH /management/branding (extended from whitelabel)
- POST /management/branding/dashboard-logo
- POST /management/branding/app-logo
- POST /management/branding/app-icons (batch)
- POST /management/branding/favicon
- DELETE /management/branding/reset-assets
- GET /branding/public/{gym_slug} (public, for app boot)
"""

import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from minio.error import S3Error
from pydantic import BaseModel
from sqlalchemy import select

from app.core.database import get_session
from app.core.datetime_utils import utc_now_naive
from app.core.tenant import TenantContext, require_branding_read, require_branding_write
from app.models.whitelabel import GymBrandingModel
from app.services.storage import storage as _storage

router = APIRouter()

# ── Constants ──────────────────────────────────────────────────

MAX_LOGO_SIZE = 5 * 1024 * 1024  # 5 MB
MAX_ICON_SIZE = 2 * 1024 * 1024  # 2 MB
MAX_FAVICON_SIZE = 512 * 1024  # 512 KB
LOGO_ALLOWED_TYPES = {"image/jpeg", "image/png", "image/webp"}
ICON_ALLOWED_TYPES = {"image/png"}
FAVICON_ALLOWED_TYPES = {"image/svg+xml", "image/png", "image/jpeg", "image/webp"}

# ── Schemas ────────────────────────────────────────────────────


class BrandingConfigResponse(BaseModel):
    """Full branding config — used by dashboard and app."""

    gym_name: str
    gym_slug: str
    app_name: str
    primary_color_hex: str
    secondary_color_hex: str
    # Legacy
    logo_url: str | None = None
    # Dashboard
    dashboard_logo_url: str | None = None
    dashboard_logo_2x_url: str | None = None
    favicon_url: str | None = None
    # App
    app_logo_url: str | None = None
    app_logo_2x_url: str | None = None
    app_icon_1024_url: str | None = None
    app_icon_192_url: str | None = None
    app_icon_512_url: str | None = None
    app_adaptive_bg_url: str | None = None
    app_adaptive_fg_url: str | None = None
    # Versioning
    brand_version: str
    # Other
    support_url: str | None = None
    onboarding_message: str | None = None
    is_active: bool


class BrandingUpdateRequest(BaseModel):
    """Partial update — only sent fields are applied."""

    app_name: str | None = None
    primary_color_hex: str | None = None
    secondary_color_hex: str | None = None
    support_url: str | None = None
    onboarding_message: str | None = None


class AssetUploadResponse(BaseModel):
    success: bool
    asset_type: str
    url: str


class BatchAssetUploadResponse(BaseModel):
    success: bool
    uploads: list[AssetUploadResponse]


class PublicBrandingResponse(BaseModel):
    """Public branding — no auth required, for app boot."""

    gym_slug: str
    gym_name: str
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
    brand_version: str


class MessageResponse(BaseModel):
    message: str


# ── Helpers ────────────────────────────────────────────────────

_HEX_COLOR_REGEX = r"^#[0-9A-Fa-f]{6}$"


async def _validate_file(file: UploadFile, allowed_types: set[str], max_size: int) -> bytes:
    """Valida e lê um arquivo enviado.

    `UploadFile.read()` do Starlette é assíncrono: sem o `await` devolvia uma
    corrotina, e o `len(data)` da checagem de tamanho estourava com
    `TypeError: object of type 'coroutine' has no len()`. Como esta função é o
    primeiro passo de todos os oito uploads de marca, nenhum deles funcionava —
    todos respondiam 500.
    """
    if file.content_type not in allowed_types:
        ext = Path(file.filename or "").suffix.lower() if file.filename else ""
        # Fallback: check extension for cases where content_type is wrong
        type_from_ext = {
            ".png": "image/png",
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".webp": "image/webp",
            ".svg": "image/svg+xml",
            ".svgz": "image/svg+xml",
        }
        if type_from_ext.get(ext) not in allowed_types:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Tipo de arquivo inválido. Permitidos: {', '.join(sorted(allowed_types))}",
            )

    data = await file.read()
    if len(data) > max_size:
        max_mb = max_size / (1024 * 1024)
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Arquivo muito grande. Máximo: {max_mb:.0f} MB",
        )
    return data


def _serialize_branding(b: GymBrandingModel) -> BrandingConfigResponse:
    return BrandingConfigResponse(
        gym_name=b.gym_name,
        gym_slug=b.gym_slug,
        app_name=b.app_name,
        primary_color_hex=b.primary_color_hex,
        secondary_color_hex=b.secondary_color_hex,
        logo_url=b.logo_url,
        dashboard_logo_url=b.dashboard_logo_url,
        dashboard_logo_2x_url=b.dashboard_logo_2x_url,
        favicon_url=b.favicon_url,
        app_logo_url=b.app_logo_url,
        app_logo_2x_url=b.app_logo_2x_url,
        app_icon_1024_url=b.app_icon_1024_url,
        app_icon_192_url=b.app_icon_192_url,
        app_icon_512_url=b.app_icon_512_url,
        app_adaptive_bg_url=b.app_adaptive_bg_url,
        app_adaptive_fg_url=b.app_adaptive_fg_url,
        brand_version=b.brand_version,
        support_url=b.support_url,
        onboarding_message=b.onboarding_message,
        is_active=b.is_active,
    )


async def _get_or_create_branding(
    session, gym_slug: str, gym_name: str, owner_user_id: str | None = None
) -> GymBrandingModel:
    """Fetch existing branding or create a new one with defaults.

    A sessão é assíncrona: sem o `await` o `execute` devolve uma corrotina e a
    linha seguinte estoura em AttributeError, derrubando todos os endpoints de
    escrita de branding com 500.
    """
    result = await session.execute(select(GymBrandingModel).where(GymBrandingModel.gym_slug == gym_slug))
    branding = result.scalar_one_or_none()

    if branding is None:
        # `owner_user_id` deixou de ser UNIQUE (migration 013), mas continua
        # sendo FK para `users.id` — gravar "" aqui violaria a FK. O
        # `unknown_*` marca a marca criada sem dono identificado, o que
        # acontece quando o tenant não traz membership.
        branding = GymBrandingModel(
            id=f"brand_{uuid.uuid4().hex[:8]}",
            owner_user_id=owner_user_id or f"unknown_{uuid.uuid4().hex[:12]}",
            gym_name=gym_name,
            gym_slug=gym_slug,
            app_name=gym_name,
        )
        session.add(branding)

    return branding


# ── Management endpoints ──────────────────────────────────────


@router.get("/management/branding", response_model=BrandingConfigResponse | None)
async def get_branding(
    tenant_ctx: TenantContext = Depends(require_branding_read),
    session=Depends(get_session),
):
    """Get full branding config for the current gym."""
    result = await session.execute(select(GymBrandingModel).where(GymBrandingModel.gym_slug == tenant_ctx.gym.slug))
    branding = result.scalar_one_or_none()
    if not branding:
        return None
    return _serialize_branding(branding)


@router.patch("/management/branding", response_model=BrandingConfigResponse)
async def update_branding(
    body: BrandingUpdateRequest,
    tenant_ctx: TenantContext = Depends(require_branding_write),
    session=Depends(get_session),
):
    """Partial update of branding (colors, texts). Auto-increments version."""
    branding = await _get_or_create_branding(
        session,
        tenant_ctx.gym.slug,
        tenant_ctx.gym.name,
        owner_user_id=tenant_ctx.membership.user_id if tenant_ctx.membership else None,
    )

    if body.app_name is not None:
        branding.app_name = body.app_name.strip()
    if body.primary_color_hex is not None:
        branding.primary_color_hex = body.primary_color_hex.upper()
    if body.secondary_color_hex is not None:
        branding.secondary_color_hex = body.secondary_color_hex.upper()
    if body.support_url is not None:
        branding.support_url = body.support_url.strip() or None
    if body.onboarding_message is not None:
        branding.onboarding_message = body.onboarding_message.strip() or None

    branding.updated_at = utc_now_naive()
    branding.increment_version()

    await session.commit()
    await session.refresh(branding)
    return _serialize_branding(branding)


@router.post("/management/branding/dashboard-logo", response_model=BrandingConfigResponse)
async def upload_dashboard_logo(
    logo: UploadFile = File(...),
    variant: str = Form("1x"),
    tenant_ctx: TenantContext = Depends(require_branding_write),
    session=Depends(get_session),
):
    """Upload dashboard logo (1x). Stored at brands/{gym_id}/dashboard/logo.png."""
    if variant not in {"1x", "2x"}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="variant must be '1x' or '2x'",
        )

    data = await _validate_file(logo, LOGO_ALLOWED_TYPES, MAX_LOGO_SIZE)

    suffix = Path(logo.filename or "logo").suffix or ".png"
    object_name = f"brands/{tenant_ctx.gym_id}/dashboard/logo{suffix}"

    try:
        logo_url = _storage.upload_to(object_name, data, logo.content_type or "image/png")
    except S3Error as exc:
        raise HTTPException(status_code=500, detail=f"Erro ao salvar logo: {exc}") from exc

    branding = await _get_or_create_branding(
        session,
        tenant_ctx.gym.slug,
        tenant_ctx.gym.name,
        owner_user_id=tenant_ctx.membership.user_id if tenant_ctx.membership else None,
    )
    if variant == "2x":
        branding.dashboard_logo_2x_url = logo_url
    else:
        branding.dashboard_logo_url = logo_url
    branding.updated_at = utc_now_naive()
    branding.increment_version()

    await session.commit()
    await session.refresh(branding)

    # Update manifest
    _storage.update_manifest(
        tenant_ctx.gym_id,
        branding.brand_version,
        _collect_asset_paths(branding),
    )

    return _serialize_branding(branding)


@router.post("/management/branding/app-logo", response_model=BrandingConfigResponse)
async def upload_app_logo(
    logo: UploadFile = File(...),
    tenant_ctx: TenantContext = Depends(require_branding_write),
    session=Depends(get_session),
):
    """Upload app splash logo. Stored at brands/{gym_id}/app/logo.png."""
    data = await _validate_file(logo, LOGO_ALLOWED_TYPES, MAX_LOGO_SIZE)

    suffix = Path(logo.filename or "logo").suffix or ".png"
    object_name = f"brands/{tenant_ctx.gym_id}/app/logo{suffix}"

    try:
        logo_url = _storage.upload_to(object_name, data, logo.content_type or "image/png")
    except S3Error as exc:
        raise HTTPException(status_code=500, detail=f"Erro ao salvar logo: {exc}") from exc

    branding = await _get_or_create_branding(
        session,
        tenant_ctx.gym.slug,
        tenant_ctx.gym.name,
        owner_user_id=tenant_ctx.membership.user_id if tenant_ctx.membership else None,
    )
    branding.app_logo_url = logo_url
    branding.updated_at = utc_now_naive()
    branding.increment_version()

    await session.commit()
    await session.refresh(branding)

    _storage.update_manifest(
        tenant_ctx.gym_id,
        branding.brand_version,
        _collect_asset_paths(branding),
    )

    return _serialize_branding(branding)


@router.post("/management/branding/app-icons", response_model=BatchAssetUploadResponse)
async def upload_app_icons(
    icon_1024: UploadFile = File(None),
    icon_192: UploadFile = File(None),
    icon_512: UploadFile = File(None),
    adaptive_bg: UploadFile = File(None),
    adaptive_fg: UploadFile = File(None),
    tenant_ctx: TenantContext = Depends(require_branding_write),
    session=Depends(get_session),
):
    """Batch upload app icons. icon_1024 auto-generates 192/512 if not provided."""
    uploads: list[AssetUploadResponse] = []

    branding = await _get_or_create_branding(
        session,
        tenant_ctx.gym.slug,
        tenant_ctx.gym.name,
        owner_user_id=tenant_ctx.membership.user_id if tenant_ctx.membership else None,
    )

    # icon_1024 — with auto-resize to 192 and 512
    if icon_1024:
        data = await _validate_file(icon_1024, ICON_ALLOWED_TYPES, MAX_ICON_SIZE)
        base_name = f"brands/{tenant_ctx.gym_id}/app/icon-1024.png"
        try:
            result_urls = _storage.upload_and_resize(
                base_name,
                data,
                "image/png",
                sizes=[(192, 192, "-192"), (512, 512, "-512")],
            )
            branding.app_icon_1024_url = result_urls.get("default")
            if "-192" in result_urls:
                branding.app_icon_192_url = result_urls["-192"]
            if "-512" in result_urls:
                branding.app_icon_512_url = result_urls["-512"]

            uploads.append(
                AssetUploadResponse(success=True, asset_type="app_icon_1024", url=result_urls.get("default", ""))
            )
        except S3Error as exc:
            raise HTTPException(status_code=500, detail=f"Erro ao salvar ícone: {exc}") from exc

    # icon_192 (manual override)
    if icon_192:
        data = await _validate_file(icon_192, ICON_ALLOWED_TYPES, MAX_ICON_SIZE)
        obj_name = f"brands/{tenant_ctx.gym_id}/app/icon-192.png"
        try:
            branding.app_icon_192_url = _storage.upload_to(obj_name, data, "image/png")
            uploads.append(
                AssetUploadResponse(
                    success=True,
                    asset_type="app_icon_192",
                    url=branding.app_icon_192_url,
                )
            )
        except S3Error as exc:
            raise HTTPException(status_code=500, detail=f"Erro ao salvar ícone: {exc}") from exc

    # icon_512 (manual override)
    if icon_512:
        data = await _validate_file(icon_512, ICON_ALLOWED_TYPES, MAX_ICON_SIZE)
        obj_name = f"brands/{tenant_ctx.gym_id}/app/icon-512.png"
        try:
            branding.app_icon_512_url = _storage.upload_to(obj_name, data, "image/png")
            uploads.append(
                AssetUploadResponse(
                    success=True,
                    asset_type="app_icon_512",
                    url=branding.app_icon_512_url,
                )
            )
        except S3Error as exc:
            raise HTTPException(status_code=500, detail=f"Erro ao salvar ícone: {exc}") from exc

    # adaptive background
    if adaptive_bg:
        data = await _validate_file(adaptive_bg, ICON_ALLOWED_TYPES, MAX_ICON_SIZE)
        obj_name = f"brands/{tenant_ctx.gym_id}/app/adaptive-bg.png"
        try:
            branding.app_adaptive_bg_url = _storage.upload_to(obj_name, data, "image/png")
            uploads.append(
                AssetUploadResponse(
                    success=True,
                    asset_type="app_adaptive_bg",
                    url=branding.app_adaptive_bg_url,
                )
            )
        except S3Error as exc:
            raise HTTPException(status_code=500, detail=f"Erro ao salvar ícone: {exc}") from exc

    # adaptive foreground
    if adaptive_fg:
        data = await _validate_file(adaptive_fg, ICON_ALLOWED_TYPES, MAX_ICON_SIZE)
        obj_name = f"brands/{tenant_ctx.gym_id}/app/adaptive-fg.png"
        try:
            branding.app_adaptive_fg_url = _storage.upload_to(obj_name, data, "image/png")
            uploads.append(
                AssetUploadResponse(
                    success=True,
                    asset_type="app_adaptive_fg",
                    url=branding.app_adaptive_fg_url,
                )
            )
        except S3Error as exc:
            raise HTTPException(status_code=500, detail=f"Erro ao salvar ícone: {exc}") from exc

    branding.updated_at = utc_now_naive()
    branding.increment_version()

    await session.commit()
    await session.refresh(branding)

    _storage.update_manifest(
        tenant_ctx.gym_id,
        branding.brand_version,
        _collect_asset_paths(branding),
    )

    return BatchAssetUploadResponse(success=True, uploads=uploads)


@router.post("/management/branding/favicon", response_model=BrandingConfigResponse)
async def upload_favicon(
    favicon: UploadFile = File(...),
    tenant_ctx: TenantContext = Depends(require_branding_write),
    session=Depends(get_session),
):
    """Upload dashboard favicon. Stored at brands/{gym_id}/dashboard/favicon.svg|png."""
    data = await _validate_file(favicon, FAVICON_ALLOWED_TYPES, MAX_FAVICON_SIZE)

    suffix = Path(favicon.filename or "favicon").suffix or ".svg"
    object_name = f"brands/{tenant_ctx.gym_id}/dashboard/favicon{suffix}"

    content_type = favicon.content_type
    if suffix == ".svg":
        content_type = "image/svg+xml"

    try:
        favicon_url = _storage.upload_to(object_name, data, content_type or "image/png")
    except S3Error as exc:
        raise HTTPException(status_code=500, detail=f"Erro ao salvar favicon: {exc}") from exc

    branding = await _get_or_create_branding(
        session,
        tenant_ctx.gym.slug,
        tenant_ctx.gym.name,
        owner_user_id=tenant_ctx.membership.user_id if tenant_ctx.membership else None,
    )
    branding.favicon_url = favicon_url
    branding.updated_at = utc_now_naive()
    branding.increment_version()

    await session.commit()
    await session.refresh(branding)

    _storage.update_manifest(
        tenant_ctx.gym_id,
        branding.brand_version,
        _collect_asset_paths(branding),
    )

    return _serialize_branding(branding)


@router.delete("/management/branding/reset-assets", response_model=MessageResponse)
async def reset_assets(
    asset: str | None = None,
    tenant_ctx: TenantContext = Depends(require_branding_write),
    session=Depends(get_session),
):
    """Remove all custom branding assets and revert to defaults."""
    result = await session.execute(select(GymBrandingModel).where(GymBrandingModel.gym_slug == tenant_ctx.gym.slug))
    branding = result.scalar_one_or_none()

    if not branding:
        return MessageResponse(message="Branding assets reset to defaults")

    asset_map = {
        "dashboard_logo": "dashboard_logo_url",
        "dashboard_logo_2x": "dashboard_logo_2x_url",
        "favicon": "favicon_url",
        "app_logo": "app_logo_url",
        "app_logo_2x": "app_logo_2x_url",
        "app_icon_1024": "app_icon_1024_url",
        "app_icon_192": "app_icon_192_url",
        "app_icon_512": "app_icon_512_url",
        "app_adaptive_bg": "app_adaptive_bg_url",
        "app_adaptive_fg": "app_adaptive_fg_url",
    }

    if asset:
        field = asset_map.get(asset)
        if field is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="asset must be a valid asset key",
            )
        url = getattr(branding, field)
        if url:
            _storage.delete_file(url)
        setattr(branding, field, None)
        message = f"Branding asset reset: {asset}"
    else:
        _storage.delete_prefix(f"brands/{tenant_ctx.gym_id}/")
        for field in asset_map.values():
            setattr(branding, field, None)
        message = "Branding assets reset to defaults"

    branding.updated_at = utc_now_naive()
    branding.increment_version()

    await session.commit()

    _storage.update_manifest(
        tenant_ctx.gym_id,
        branding.brand_version,
        _collect_asset_paths(branding),
    )

    return MessageResponse(message=message)


# ── Public endpoint (no auth) ─────────────────────────────────


@router.get("/branding/public/{gym_slug}", response_model=PublicBrandingResponse)
async def get_public_branding(
    gym_slug: str,
    session=Depends(get_session),
):
    """Public branding config — no authentication. Used by app on boot."""
    slug = gym_slug.strip().lower()
    slug = slug.replace("_", "-")

    result = await session.execute(
        select(GymBrandingModel).where(
            GymBrandingModel.gym_slug == slug,
            GymBrandingModel.is_active.is_(True),
        )
    )
    branding = result.scalar_one_or_none()

    if branding is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Branding not found for this gym",
        )

    return PublicBrandingResponse(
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
    )


# ── Internal helpers ──────────────────────────────────────────


def _collect_asset_paths(b: GymBrandingModel) -> dict[str, str]:
    """Collect all asset URLs into a manifest-friendly dict."""
    paths = {}
    if b.dashboard_logo_url:
        paths["dashboard_logo"] = b.dashboard_logo_url
    if b.dashboard_logo_2x_url:
        paths["dashboard_logo_2x"] = b.dashboard_logo_2x_url
    if b.favicon_url:
        paths["favicon"] = b.favicon_url
    if b.app_logo_url:
        paths["app_logo"] = b.app_logo_url
    if b.app_logo_2x_url:
        paths["app_logo_2x"] = b.app_logo_2x_url
    if b.app_icon_1024_url:
        paths["app_icon_1024"] = b.app_icon_1024_url
    if b.app_icon_192_url:
        paths["app_icon_192"] = b.app_icon_192_url
    if b.app_icon_512_url:
        paths["app_icon_512"] = b.app_icon_512_url
    if b.app_adaptive_bg_url:
        paths["adaptive_bg"] = b.app_adaptive_bg_url
    if b.app_adaptive_fg_url:
        paths["adaptive_fg"] = b.app_adaptive_fg_url
    return paths
