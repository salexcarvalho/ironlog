"""IronLog API — Tenant isolation and RBAC middleware."""

from dataclasses import dataclass, field

from fastapi import Depends, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.dependencies import get_current_user
from app.core.errors import (
    missing_tenant_error,
    permission_denied_error,
    tenant_access_denied_error,
)
from app.models.gym import GymMembershipModel, GymModel, PermissionModel
from app.models.user import UserModel


@dataclass
class TenantContext:
    """Holds resolved tenant context for the current request."""

    gym_id: str
    gym: GymModel | None = None
    membership: GymMembershipModel | None = None
    role: str = ""
    permissions: list[str] = field(default_factory=list)

    def has_permission(self, resource: str, action: str) -> bool:
        """Check if the role has a specific permission."""
        perm_str = f"{resource}:{action}"
        # Owner keeps implicit full access.
        if self.role == "owner":
            return True
        return perm_str in self.permissions


# ── Dependency: resolve tenant context ──


async def get_tenant_context(
    request: Request,
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> TenantContext:
    """Extract X-Gym-Id header, validate membership, return TenantContext."""
    gym_id = request.headers.get("X-Gym-Id")

    if not gym_id:
        # Fallback for endpoints that already carry gym_id in path (e.g. /gyms/{gym_id}/members).
        path_gym_id = request.path_params.get("gym_id")
        if isinstance(path_gym_id, str):
            normalized = path_gym_id.strip()
            if normalized:
                gym_id = normalized

    if not gym_id and getattr(user, "is_superuser", False) is True:
        # Superusers can operate cross-tenant; when no explicit tenant is provided,
        # default to the first active gym so tenant-scoped endpoints keep working.
        fallback_result = await session.execute(
            select(GymModel).where(GymModel.status == "active").order_by(GymModel.name)
        )
        fallback_gym = fallback_result.scalars().first()
        if fallback_gym:
            gym_id = fallback_gym.id

    if not gym_id:
        raise missing_tenant_error()

    # Lookup membership
    membership_result = await session.execute(
        select(GymMembershipModel)
        .where(GymMembershipModel.user_id == user.id)
        .where(GymMembershipModel.gym_id == gym_id)
        .where(GymMembershipModel.is_active.is_(True))
    )
    membership = membership_result.scalar_one_or_none()

    if not membership and getattr(user, "is_superuser", False) is not True:
        raise tenant_access_denied_error(gym_id)

    # Lookup gym
    gym_result = await session.execute(
        select(GymModel).where(GymModel.id == gym_id).where(GymModel.status == "active")
    )
    gym = gym_result.scalar_one_or_none()

    if not gym:
        raise tenant_access_denied_error(gym_id)

    if membership:
        role = membership.role
        # Resolve permissions
        perm_result = await session.execute(
            select(PermissionModel).where(PermissionModel.role == membership.role)
        )
        perms = perm_result.scalars().all()
        permission_strings = [f"{p.resource}:{p.action}" for p in perms]
    else:
        # Super user bypass context (no membership)
        role = "owner"
        permission_strings = [] # owner breaks early in has_permission

    ctx = TenantContext(
        gym_id=gym_id,
        gym=gym,
        membership=membership,
        role=role,
        permissions=permission_strings,
    )

    # Store on request.state for downstream use
    request.state.gym_id = gym_id
    request.state.role = role
    request.state.permissions = permission_strings

    return ctx


# ── Dependency: require specific permission ──


def require_permission(resource: str, action: str):
    """Factory: return dependency that checks resource:action permission."""

    async def _check(tenant_ctx: TenantContext = Depends(get_tenant_context)) -> TenantContext:
        if not tenant_ctx.has_permission(resource, action):
            raise permission_denied_error(resource, action)
        return tenant_ctx

    return _check


# ── Convenience aliases ──


require_members_read = require_permission("members", "read")
require_members_write = require_permission("members", "write")
require_members_delete = require_permission("members", "delete")
require_overview_read = require_permission("overview", "read")
require_exercises_read = require_permission("exercises", "read")
require_exercises_write = require_permission("exercises", "write")
require_exercises_delete = require_permission("exercises", "delete")
require_muscle_groups_read = require_permission("muscle-groups", "read")
require_muscle_groups_write = require_permission("muscle-groups", "write")
require_templates_read = require_permission("templates", "read")
require_templates_write = require_permission("templates", "write")
require_templates_delete = require_permission("templates", "delete")
require_social_read = require_permission("social", "read")
require_social_write = require_permission("social", "write")
require_ranking_read = require_permission("ranking", "read")
require_ranking_write = require_permission("ranking", "write")
require_moderation_write = require_permission("moderation", "write")
require_privacy_read = require_permission("privacy", "read")
require_privacy_write = require_permission("privacy", "write")
require_agenda_read = require_permission("agenda", "read")
require_agenda_write = require_permission("agenda", "write")
require_branding_read = require_permission("branding", "read")
require_branding_write = require_permission("branding", "write")
require_consultations_read = require_permission("consultations", "read")
require_consultations_write = require_permission("consultations", "write")
require_referrals_read = require_permission("referrals", "read")
require_premium_read = require_permission("premium", "read")
require_metrics_read = require_permission("metrics", "read")
require_permissions_read = require_permission("permissions", "read")
require_permissions_write = require_permission("permissions", "write")
require_permissions_delete = require_permission("permissions", "delete")
