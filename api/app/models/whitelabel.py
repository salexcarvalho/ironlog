"""IronLog API — White-label branding models for gyms."""

from datetime import datetime

from sqlmodel import Field, SQLModel

from app.core.datetime_utils import utc_now_naive


class GymBrandingModel(SQLModel, table=True):
    __tablename__ = "gym_brandings"

    id: str = Field(primary_key=True)
    # Não é UNIQUE: a chave real é `gym_slug`. Enquanto este campo foi único,
    # o dono de duas academias recebia 500 (IntegrityError) ao configurar a
    # marca da segunda — cenário normal de rede/franquia.
    owner_user_id: str = Field(foreign_key="users.id", index=True)
    gym_name: str
    gym_slug: str = Field(unique=True, index=True)
    app_name: str

    # Colors
    primary_color_hex: str = Field(default="#FF6B35")
    secondary_color_hex: str = Field(default="#0B1220")

    # Legacy logo (backward compatible)
    logo_url: str | None = None

    # ── Dashboard assets ─────────────────────────────────────
    dashboard_logo_url: str | None = None
    dashboard_logo_2x_url: str | None = None
    favicon_url: str | None = None

    # ── App mobile assets ─────────────────────────────────────
    app_logo_url: str | None = None
    app_logo_2x_url: str | None = None
    app_icon_1024_url: str | None = None
    app_icon_192_url: str | None = None
    app_icon_512_url: str | None = None
    app_adaptive_bg_url: str | None = None
    app_adaptive_fg_url: str | None = None

    # ── Versioning ────────────────────────────────────────────
    brand_version: str = Field(default="v1")

    # ── Other ─────────────────────────────────────────────────
    support_url: str | None = None
    onboarding_message: str | None = None
    is_active: bool = Field(default=True, index=True)
    created_at: datetime = Field(default_factory=utc_now_naive)
    updated_at: datetime = Field(default_factory=utc_now_naive)

    def increment_version(self) -> None:
        """Increment brand_version (v1 → v2 → v3 ...)."""
        current = self.brand_version
        if current.startswith("v"):
            try:
                num = int(current[1:])
                self.brand_version = f"v{num + 1}"
            except ValueError:
                self.brand_version = "v1"
        else:
            self.brand_version = "v1"
