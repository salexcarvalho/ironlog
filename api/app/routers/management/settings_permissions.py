"""Management router — settings permissions."""

import uuid
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.errors import not_found_error
from app.core.seed_permissions import DEFAULT_PERMISSIONS
from app.core.tenant import (
    TenantContext,
    get_tenant_context,
    require_members_write,
    require_metrics_read,
    require_overview_read,
    require_permissions_delete,
    require_permissions_read,
    require_permissions_write,
    require_ranking_write,
)
from app.models.consultation import ConsultationMessageModel, ConsultationModel
from app.models.gym import GymMembershipModel, GymModel, PermissionModel
from app.models.management import GymAchievementModel, GymSettingsModel, GymXPRuleModel
from app.models.marketplace import ProfessionalProfileModel
from app.models.privacy import AuditLogModel, PrivacyRequestModel
from app.models.referral import ReferralClaimModel, ReferralCodeModel
from app.models.social_ranking import (
    ContentReportModel,
    LeaderboardSnapshotModel,
    SocialPreferenceModel,
)
from app.models.user import UserModel
from app.models.workout import (
    WorkoutSessionModel,
)
from app.routers.management._common import LEADERBOARD_CAP_KG, _get_gym_user_ids, _normalize_consultation_status

router = APIRouter()


# S11: SETTINGS + GLOBAL METRICS
# =============================================================================


class GymSettingsUpdate(BaseModel):
    unit_system: str = "kg"
    language: str = "pt"
    notifications_enabled: bool = True


class GymSettingsResponse(BaseModel):
    gym_id: str
    unit_system: str
    language: str
    notifications_enabled: bool


# =============================================================================
# PERMISSIONS MANAGEMENT
# =============================================================================


class PermissionResponse(BaseModel):
    id: str
    role: str
    resource: str
    action: str


class PermissionCreate(BaseModel):
    role: str
    resource: str
    action: str


class PermissionMeResponse(BaseModel):
    role: str
    permissions: list[str]


class PermissionMatrixResponse(BaseModel):
    roles: list[str]
    resources: list[str]
    actions: list[str]
    matrix: dict[str, dict[str, list[str]]]
    current_role: str
    current_permissions: list[str]


class PermissionMatrixUpdate(BaseModel):
    matrix: dict[str, dict[str, list[str]]] = Field(default_factory=dict)


@router.get("/management/permissions", response_model=list[PermissionResponse])
async def list_permissions(
    role_filter: str | None = Query(None),
    tenant_ctx: TenantContext = Depends(require_permissions_read),
    session: AsyncSession = Depends(get_session),
):
    """List all permissions (global, not tenant-scoped)."""
    query = select(PermissionModel).order_by(PermissionModel.role, PermissionModel.resource)
    if role_filter:
        query = query.where(PermissionModel.role == role_filter)
    result = await session.execute(query)
    perms = result.scalars().all()
    return [PermissionResponse(id=p.id, role=p.role, resource=p.resource, action=p.action) for p in perms]


@router.get("/management/permissions/me", response_model=PermissionMeResponse)
async def get_my_permissions(
    tenant_ctx: TenantContext = Depends(get_tenant_context),
):
    """Return effective role and permissions for current tenant context."""
    if tenant_ctx.role == "owner":
        # Owner has implicit full access on backend.
        return PermissionMeResponse(role=tenant_ctx.role, permissions=["*:*"])
    return PermissionMeResponse(
        role=tenant_ctx.role,
        permissions=sorted(set(tenant_ctx.permissions)),
    )


@router.get("/management/permissions/matrix", response_model=PermissionMatrixResponse)
async def get_permissions_matrix(
    tenant_ctx: TenantContext = Depends(require_permissions_read),
    session: AsyncSession = Depends(get_session),
):
    """Return permissions grouped in matrix role -> resource -> actions."""
    rows = (
        (
            await session.execute(
                select(PermissionModel).order_by(
                    PermissionModel.role,
                    PermissionModel.resource,
                    PermissionModel.action,
                )
            )
        )
        .scalars()
        .all()
    )

    role_set = {"owner", "manager", "professional", "staff"}
    resource_set = {resource for _, resource, _ in DEFAULT_PERMISSIONS}
    action_set = {action for _, _, action in DEFAULT_PERMISSIONS}
    for row in rows:
        role_set.add(row.role)
        resource_set.add(row.resource)
        action_set.add(row.action)

    roles = sorted(role_set, key=lambda role: {"owner": 0, "manager": 1, "professional": 2, "staff": 3}.get(role, 99))
    resources = sorted(resource_set)
    actions = sorted(action_set)

    matrix: dict[str, dict[str, list[str]]] = {role: {resource: [] for resource in resources} for role in roles}
    for row in rows:
        matrix.setdefault(row.role, {})
        matrix[row.role].setdefault(row.resource, [])
        if row.action not in matrix[row.role][row.resource]:
            matrix[row.role][row.resource].append(row.action)

    for role in matrix:
        for resource in matrix[role]:
            matrix[role][resource] = sorted(matrix[role][resource])

    current_permissions = ["*:*"] if tenant_ctx.role == "owner" else sorted(set(tenant_ctx.permissions))
    return PermissionMatrixResponse(
        roles=roles,
        resources=resources,
        actions=actions,
        matrix=matrix,
        current_role=tenant_ctx.role,
        current_permissions=current_permissions,
    )


@router.put("/management/permissions/matrix", response_model=PermissionMatrixResponse)
async def update_permissions_matrix(
    body: PermissionMatrixUpdate,
    tenant_ctx: TenantContext = Depends(require_permissions_write),
    session: AsyncSession = Depends(get_session),
):
    """Batch update permissions matrix for roles/resources/actions."""
    if tenant_ctx.role != "owner":
        raise HTTPException(status_code=403, detail="Only owner can update permission matrix")

    requested = body.matrix or {}
    valid_roles = {"owner", "manager", "professional", "staff"}

    desired_set: set[tuple[str, str, str]] = set()
    touched_roles: set[str] = set()
    for role, resources in requested.items():
        role_key = (role or "").strip().lower()
        if role_key not in valid_roles:
            continue
        touched_roles.add(role_key)
        for resource, actions in (resources or {}).items():
            resource_key = (resource or "").strip().lower()
            if not resource_key:
                continue
            for action in actions or []:
                action_key = (action or "").strip().lower()
                if not action_key:
                    continue
                desired_set.add((role_key, resource_key, action_key))

    if touched_roles:
        existing_rows = (
            (await session.execute(select(PermissionModel).where(PermissionModel.role.in_(touched_roles))))
            .scalars()
            .all()
        )
    else:
        existing_rows = []

    existing_set = {(row.role, row.resource, row.action) for row in existing_rows}
    to_delete = [row for row in existing_rows if (row.role, row.resource, row.action) not in desired_set]
    to_add = desired_set - existing_set

    for row in to_delete:
        await session.delete(row)
    for role, resource, action in to_add:
        session.add(
            PermissionModel(
                id=f"perm_{uuid.uuid4().hex[:10]}",
                role=role,
                resource=resource,
                action=action,
            )
        )

    await session.commit()
    return await get_permissions_matrix(tenant_ctx=tenant_ctx, session=session)


@router.post("/management/permissions", response_model=PermissionResponse)
async def create_permission(
    body: PermissionCreate,
    tenant_ctx: TenantContext = Depends(require_permissions_write),
    session: AsyncSession = Depends(get_session),
):
    """Create a new permission."""
    p = PermissionModel(
        id=f"perm_{uuid.uuid4().hex[:8]}",
        role=body.role,
        resource=body.resource,
        action=body.action,
    )
    session.add(p)
    await session.commit()
    await session.refresh(p)
    return PermissionResponse(id=p.id, role=p.role, resource=p.resource, action=p.action)


@router.delete("/management/permissions/{permission_id}")
async def delete_permission(
    permission_id: str,
    tenant_ctx: TenantContext = Depends(require_permissions_delete),
    session: AsyncSession = Depends(get_session),
):
    """Delete a permission."""
    result = await session.execute(select(PermissionModel).where(PermissionModel.id == permission_id))
    p = result.scalar_one_or_none()
    if not p:
        raise not_found_error("Permission")
    await session.delete(p)
    await session.commit()
    return {"success": True}


@router.get("/management/settings", response_model=GymSettingsResponse)
async def get_settings(
    tenant_ctx: TenantContext = Depends(require_overview_read),
    session: AsyncSession = Depends(get_session),
):
    """Get gym settings."""
    result = await session.execute(select(GymSettingsModel).where(GymSettingsModel.gym_id == tenant_ctx.gym_id))
    row = result.scalar_one_or_none()
    if not row:
        return GymSettingsResponse(
            gym_id=tenant_ctx.gym_id,
            unit_system="kg",
            language="pt",
            notifications_enabled=True,
        )
    return GymSettingsResponse(
        gym_id=tenant_ctx.gym_id,
        unit_system=row.unit_system,
        language=row.language,
        notifications_enabled=row.notifications_enabled,
    )


@router.patch("/management/settings", response_model=GymSettingsResponse)
async def update_settings(
    body: GymSettingsUpdate,
    tenant_ctx: TenantContext = Depends(require_members_write),
    session: AsyncSession = Depends(get_session),
):
    """Update gym settings."""
    result = await session.execute(select(GymSettingsModel).where(GymSettingsModel.gym_id == tenant_ctx.gym_id))
    row = result.scalar_one_or_none()
    if row:
        row.unit_system = body.unit_system
        row.language = body.language
        row.notifications_enabled = body.notifications_enabled
        row.updated_at = datetime.utcnow()
    else:
        row = GymSettingsModel(
            id=f"gset_{uuid.uuid4().hex[:10]}",
            gym_id=tenant_ctx.gym_id,
            unit_system=body.unit_system,
            language=body.language,
            notifications_enabled=body.notifications_enabled,
        )
        session.add(row)

    await session.commit()
    await session.refresh(row)
    return GymSettingsResponse(
        gym_id=tenant_ctx.gym_id,
        unit_system=row.unit_system,
        language=row.language,
        notifications_enabled=row.notifications_enabled,
    )


@router.get("/management/metrics/global")
async def get_global_metrics(
    tenant_ctx: TenantContext = Depends(require_metrics_read),
    session: AsyncSession = Depends(get_session),
):
    """Get global metrics for the gym."""
    now = datetime.utcnow()

    # Active members
    active_result = await session.execute(
        select(func.count())
        .select_from(GymMembershipModel)
        .where(GymMembershipModel.gym_id == tenant_ctx.gym_id)
        .where(GymMembershipModel.is_active == True)
    )
    active_members = active_result.scalar() or 0

    # Workouts this week
    week_start = now - timedelta(days=now.weekday())
    workouts_result = await session.execute(
        select(func.count(WorkoutSessionModel.id))
        .join(UserModel, WorkoutSessionModel.user_id == UserModel.id)
        .join(GymMembershipModel, UserModel.id == GymMembershipModel.user_id)
        .where(GymMembershipModel.gym_id == tenant_ctx.gym_id)
        .where(WorkoutSessionModel.started_at >= week_start)
    )
    workouts_week = workouts_result.scalar() or 0

    # Revenue (placeholder — would need subscription tracking)
    revenue = 0.0

    return {
        "active_members": active_members,
        "workouts_this_week": workouts_week,
        "estimated_revenue": revenue,
        "churn_rate": 0.0,
        "nps_score": 0,
    }


def _month_key(dt_value: datetime | None) -> str:
    if not dt_value:
        return "unknown"
    return f"{dt_value.year:04d}-{dt_value.month:02d}"


@router.post("/management/social/leaderboard/snapshots/generate")
async def generate_leaderboard_snapshot(
    period: str = Query("weekly", pattern="^(weekly|monthly)$"),
    tenant_ctx: TenantContext = Depends(require_ranking_write),
    session: AsyncSession = Depends(get_session),
):
    """Generate and persist leaderboard snapshot for the active gym and period."""
    now = datetime.utcnow()
    if period == "weekly":
        cutoff = now - timedelta(days=now.weekday())
    else:
        cutoff = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    subquery = (
        select(
            UserModel.id.label("user_id"),
            UserModel.name.label("user_name"),
            func.coalesce(func.sum(WorkoutSessionModel.total_volume_kg), 0).label("total_volume"),
            func.count(WorkoutSessionModel.id).label("session_count"),
        )
        .join(GymMembershipModel, UserModel.id == GymMembershipModel.user_id)
        .join(
            SocialPreferenceModel,
            and_(
                SocialPreferenceModel.user_id == UserModel.id,
                SocialPreferenceModel.gym_id == tenant_ctx.gym_id,
            ),
        )
        .outerjoin(
            WorkoutSessionModel,
            and_(
                WorkoutSessionModel.user_id == UserModel.id,
                WorkoutSessionModel.started_at >= cutoff,
            ),
        )
        .where(GymMembershipModel.gym_id == tenant_ctx.gym_id)
        .where(GymMembershipModel.is_active == True)
        .where(SocialPreferenceModel.ranking_opt_in == True)
        .group_by(UserModel.id, UserModel.name)
        .subquery()
    )

    result = await session.execute(
        select(
            subquery.c.user_id,
            subquery.c.user_name,
            func.least(subquery.c.total_volume, LEADERBOARD_CAP_KG).label("score"),
            subquery.c.total_volume.label("volume_kg"),
            subquery.c.session_count,
        )
        .order_by(subquery.c.score.desc())
        .limit(50)
    )
    rows = result.all()

    for i, row in enumerate(rows):
        session.add(
            LeaderboardSnapshotModel(
                id=f"lbs_{uuid.uuid4().hex[:12]}",
                gym_id=tenant_ctx.gym_id,
                period=period,
                user_id=row.user_id,
                user_name=row.user_name,
                score=float(row.score or 0),
                position=i + 1,
                volume_kg=float(row.volume_kg or 0),
                session_count=int(row.session_count or 0),
                snapshot_date=now,
                created_at=now,
            )
        )

    await session.commit()

    total_snapshots_result = await session.execute(
        select(func.count(LeaderboardSnapshotModel.id)).where(
            LeaderboardSnapshotModel.gym_id == tenant_ctx.gym_id,
            LeaderboardSnapshotModel.period == period,
        )
    )
    total_snapshots = int(total_snapshots_result.scalar() or 0)

    top_entry = rows[0] if rows else None
    return {
        "success": True,
        "period": period,
        "generated_at": now.isoformat(),
        "entries_written": len(rows),
        "total_snapshots": total_snapshots,
        "top_entry": {
            "user_id": top_entry.user_id,
            "user_name": top_entry.user_name,
            "score": round(float(top_entry.score or 0), 1),
        }
        if top_entry
        else None,
    }


@router.get("/management/metrics/ops")
async def get_ops_insights(
    tenant_ctx: TenantContext = Depends(require_metrics_read),
    session: AsyncSession = Depends(get_session),
):
    """Operational cockpit metrics for dashboard management."""
    now = datetime.utcnow()
    gym_user_ids = await _get_gym_user_ids(tenant_ctx, session)

    # 1) Consultations: funnel + response SLA
    consultations_result = await session.execute(
        select(ConsultationModel).where(ConsultationModel.professional_user_id.in_(gym_user_ids))
    )
    consultations = consultations_result.scalars().all()
    status_funnel: dict[str, int] = {}
    consultation_ids: list[str] = []
    professional_by_consultation: dict[str, str] = {}
    for consultation in consultations:
        normalized_status = _normalize_consultation_status(consultation.status)
        status_funnel[normalized_status] = status_funnel.get(normalized_status, 0) + 1
        consultation_ids.append(consultation.id)
        professional_by_consultation[consultation.id] = consultation.professional_user_id

    messages_result = (
        await session.execute(
            select(ConsultationMessageModel)
            .where(ConsultationMessageModel.consultation_id.in_(consultation_ids))
            .order_by(ConsultationMessageModel.consultation_id, ConsultationMessageModel.created_at)
        )
        if consultation_ids
        else None
    )
    messages = messages_result.scalars().all() if messages_result else []

    by_consultation: dict[str, list[ConsultationMessageModel]] = {}
    for message in messages:
        by_consultation.setdefault(message.consultation_id, []).append(message)

    response_times_hours: list[float] = []
    pending_responses = 0
    sla_breached = 0
    sla_threshold_hours = 24.0

    for consultation_id, msgs in by_consultation.items():
        professional_user_id = professional_by_consultation.get(consultation_id)
        if not professional_user_id:
            continue

        first_client_msg = next(
            (m for m in msgs if m.sender_user_id != professional_user_id),
            None,
        )
        if not first_client_msg:
            continue

        first_prof_reply = next(
            (
                m
                for m in msgs
                if m.sender_user_id == professional_user_id and m.created_at > first_client_msg.created_at
            ),
            None,
        )
        if first_prof_reply:
            delta_hours = (first_prof_reply.created_at - first_client_msg.created_at).total_seconds() / 3600
            response_times_hours.append(delta_hours)
            continue

        pending_responses += 1
        elapsed_hours = (now - first_client_msg.created_at).total_seconds() / 3600
        if elapsed_hours > sla_threshold_hours:
            sla_breached += 1

    within_sla_count = sum(1 for value in response_times_hours if value <= sla_threshold_hours)
    responded_count = len(response_times_hours)
    avg_response_hours = round(sum(response_times_hours) / responded_count, 2) if responded_count else None
    within_sla_rate = round((within_sla_count / responded_count) * 100, 2) if responded_count else None

    # 2) Marketplace: pricing + state distribution + rating evolution
    profiles_result = await session.execute(
        select(ProfessionalProfileModel).where(
            ProfessionalProfileModel.user_id.in_(gym_user_ids),
            ProfessionalProfileModel.is_active == True,
        )
    )
    profiles = profiles_result.scalars().all()

    prices = [float(profile.session_price_brl) for profile in profiles if profile.session_price_brl is not None]
    avg_price = round(sum(prices) / len(prices), 2) if prices else None
    min_price = round(min(prices), 2) if prices else None
    max_price = round(max(prices), 2) if prices else None

    state_distribution: dict[str, int] = {}
    for profile in profiles:
        state = (profile.state or "N/A").strip().upper()
        state_distribution[state] = state_distribution.get(state, 0) + 1

    evolution_map: dict[str, dict[str, float]] = {}
    weighted_rating_total = 0.0
    weighted_rating_count = 0
    for profile in profiles:
        month = _month_key(profile.created_at)
        bucket = evolution_map.setdefault(
            month,
            {
                "month": month,
                "profiles": 0,
                "rating_avg_sum": 0.0,
                "rating_count_sum": 0,
            },
        )
        bucket["profiles"] += 1
        bucket["rating_avg_sum"] += float(profile.rating_avg or 0)
        bucket["rating_count_sum"] += int(profile.rating_count or 0)
        if profile.rating_count and profile.rating_count > 0:
            weighted_rating_total += float(profile.rating_avg or 0) * int(profile.rating_count)
            weighted_rating_count += int(profile.rating_count)

    rating_evolution = []
    for month in sorted(evolution_map.keys()):
        row = evolution_map[month]
        profiles_count = int(row["profiles"])
        avg_rating = round(row["rating_avg_sum"] / profiles_count, 2) if profiles_count else 0.0
        rating_evolution.append(
            {
                "month": month,
                "profiles": profiles_count,
                "rating_avg": avg_rating,
                "rating_count": int(row["rating_count_sum"]),
            }
        )

    rating_avg_weighted = round(weighted_rating_total / weighted_rating_count, 2) if weighted_rating_count else 0.0

    # 3) Referrals: generated -> claimed -> completed + reward impact
    referral_codes_result = await session.execute(
        select(ReferralCodeModel).where(ReferralCodeModel.user_id.in_(gym_user_ids))
    )
    referral_codes = referral_codes_result.scalars().all()
    code_ids = [code.id for code in referral_codes]

    referral_claims_result = (
        await session.execute(select(ReferralClaimModel).where(ReferralClaimModel.referral_code_id.in_(code_ids)))
        if code_ids
        else None
    )
    referral_claims = referral_claims_result.scalars().all() if referral_claims_result else []

    generated_count = len(referral_codes)
    claimed_count = sum(1 for claim in referral_claims if claim.status in ("claimed", "completed"))
    completed_count = sum(1 for claim in referral_claims if claim.status == "completed")
    total_reward_days = sum(int(claim.reward_days or 0) for claim in referral_claims if claim.status == "completed")
    avg_reward_days = round(total_reward_days / completed_count, 2) if completed_count else 0.0

    # 4) Social Ops: leaderboard snapshot health + moderation
    latest_weekly_result = await session.execute(
        select(LeaderboardSnapshotModel)
        .where(
            LeaderboardSnapshotModel.gym_id == tenant_ctx.gym_id,
            LeaderboardSnapshotModel.period == "weekly",
        )
        .order_by(LeaderboardSnapshotModel.snapshot_date.desc())
        .limit(1)
    )
    latest_monthly_result = await session.execute(
        select(LeaderboardSnapshotModel)
        .where(
            LeaderboardSnapshotModel.gym_id == tenant_ctx.gym_id,
            LeaderboardSnapshotModel.period == "monthly",
        )
        .order_by(LeaderboardSnapshotModel.snapshot_date.desc())
        .limit(1)
    )
    latest_weekly = latest_weekly_result.scalar_one_or_none()
    latest_monthly = latest_monthly_result.scalar_one_or_none()

    snapshot_count_result = await session.execute(
        select(func.count(LeaderboardSnapshotModel.id)).where(LeaderboardSnapshotModel.gym_id == tenant_ctx.gym_id)
    )
    snapshot_count = int(snapshot_count_result.scalar() or 0)

    reports_result = await session.execute(
        select(ContentReportModel).where(ContentReportModel.gym_id == tenant_ctx.gym_id)
    )
    reports = reports_result.scalars().all()
    report_status = {"pending": 0, "reviewing": 0, "resolved": 0, "dismissed": 0}
    resolution_hours: list[float] = []
    for report in reports:
        report_status[report.status] = report_status.get(report.status, 0) + 1
        if report.resolved_at:
            resolution_hours.append((report.resolved_at - report.created_at).total_seconds() / 3600)

    moderation_avg_resolution_hours = (
        round(sum(resolution_hours) / len(resolution_hours), 2) if resolution_hours else None
    )

    # 5) Compliance Ops: inbox + audit pulse
    privacy_rows_result = await session.execute(
        select(PrivacyRequestModel)
        .where(PrivacyRequestModel.gym_id == tenant_ctx.gym_id)
        .order_by(PrivacyRequestModel.created_at.desc())
    )
    privacy_requests = privacy_rows_result.scalars().all()
    overdue_requests = [
        request
        for request in privacy_requests
        if request.status not in ("completed", "rejected") and request.sla_due_at < now
    ]
    privacy_inbox = [
        {
            "id": request.id,
            "request_type": request.request_type,
            "status": request.status,
            "sla_due_at": request.sla_due_at.isoformat(),
            "created_at": request.created_at.isoformat(),
            "is_overdue": request in overdue_requests,
        }
        for request in privacy_requests[:8]
    ]

    audit_rows_result = await session.execute(
        select(AuditLogModel)
        .where(AuditLogModel.gym_id == tenant_ctx.gym_id)
        .order_by(AuditLogModel.created_at.desc())
        .limit(200)
    )
    audit_rows = audit_rows_result.scalars().all()
    audit_24h_count = sum(1 for row in audit_rows if row.created_at >= now - timedelta(hours=24))

    # 6) Data quality coverage (cross-tenant + current tenant flags)
    gyms_result = await session.execute(select(GymModel.id).where(GymModel.status == "active"))
    gym_ids = [row[0] for row in gyms_result.all()]

    settings_result = await session.execute(select(GymSettingsModel.gym_id))
    settings_gym_ids = {row[0] for row in settings_result.all()}

    xp_rules_result = await session.execute(select(GymXPRuleModel.gym_id))
    xp_gym_ids = {row[0] for row in xp_rules_result.all()}

    achievements_result = await session.execute(select(GymAchievementModel.gym_id))
    achievement_gym_ids = {row[0] for row in achievements_result.all()}

    total_gyms = len(gym_ids)
    gyms_without_settings = sum(1 for gym_id in gym_ids if gym_id not in settings_gym_ids)
    gyms_without_xp_rules = sum(1 for gym_id in gym_ids if gym_id not in xp_gym_ids)
    gyms_without_achievements = sum(1 for gym_id in gym_ids if gym_id not in achievement_gym_ids)

    return {
        "generated_at": now.isoformat(),
        "consultations": {
            "total": len(consultations),
            "status_funnel": status_funnel,
            "sla": {
                "threshold_hours": sla_threshold_hours,
                "avg_response_hours": avg_response_hours,
                "within_sla_rate": within_sla_rate,
                "pending_responses": pending_responses,
                "breached": sla_breached,
                "responded_count": responded_count,
            },
        },
        "marketplace": {
            "active_profiles": len(profiles),
            "price": {
                "average_brl": avg_price,
                "min_brl": min_price,
                "max_brl": max_price,
            },
            "state_distribution": state_distribution,
            "rating": {
                "weighted_avg": rating_avg_weighted,
                "total_count": weighted_rating_count,
                "evolution": rating_evolution,
            },
        },
        "referrals": {
            "pipeline": {
                "generated": generated_count,
                "claimed": claimed_count,
                "completed": completed_count,
            },
            "reward_days": {
                "total": total_reward_days,
                "average_per_completed": avg_reward_days,
            },
        },
        "social_ops": {
            "leaderboard_snapshots": {
                "total": snapshot_count,
                "weekly_last_generated_at": latest_weekly.snapshot_date.isoformat() if latest_weekly else None,
                "monthly_last_generated_at": latest_monthly.snapshot_date.isoformat() if latest_monthly else None,
            },
            "moderation": {
                "total_reports": len(reports),
                "status": report_status,
                "avg_resolution_hours": moderation_avg_resolution_hours,
            },
        },
        "compliance_ops": {
            "privacy_requests": {
                "total": len(privacy_requests),
                "pending": sum(1 for request in privacy_requests if request.status == "pending"),
                "processing": sum(1 for request in privacy_requests if request.status == "processing"),
                "overdue": len(overdue_requests),
                "completed": sum(1 for request in privacy_requests if request.status == "completed"),
                "inbox": privacy_inbox,
            },
            "audit": {
                "total_recent": len(audit_rows),
                "last_24h": audit_24h_count,
            },
        },
        "data_quality": {
            "coverage_cards": {
                "total_gyms": total_gyms,
                "gyms_without_settings": gyms_without_settings,
                "gyms_without_xp_rules": gyms_without_xp_rules,
                "gyms_without_achievements": gyms_without_achievements,
            },
            "current_tenant": {
                "gym_id": tenant_ctx.gym_id,
                "has_settings": tenant_ctx.gym_id in settings_gym_ids,
                "has_xp_rules": tenant_ctx.gym_id in xp_gym_ids,
                "has_achievements": tenant_ctx.gym_id in achievement_gym_ids,
            },
        },
    }
