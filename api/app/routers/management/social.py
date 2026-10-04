"""Management router — social."""

import uuid
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.dependencies import get_current_user
from app.core.errors import not_found_error
from app.core.logger import logger
from app.core.tenant import (
    TenantContext,
    require_moderation_write,
    require_social_read,
    require_social_write,
)
from app.models.gym import GymMembershipModel
from app.models.social_ranking import (
    ContentReportModel,
    LeaderboardSnapshotModel,
    SocialPreferenceModel,
)
from app.models.user import UserModel
from app.models.workout import (
    WorkoutSessionModel,
)
from app.routers.management._common import LEADERBOARD_CAP_KG
from app.routers.management.schemas import (
    ContentReportCreate,
    ContentReportListItem,
    ContentReportResponse,
    LeaderboardEntry,
    LeaderboardResponse,
    ModerationReportList,
    ResolveReportRequest,
    SocialPreferenceResponse,
    SocialPreferenceUpdate,
)

router = APIRouter()


# ── Social Preferences (S3) ──


@router.get("/social/preferences", response_model=SocialPreferenceResponse)
async def get_social_preferences(
    tenant_ctx: TenantContext = Depends(require_social_read),
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Get current user's social preferences for the active gym."""
    result = await session.execute(
        select(SocialPreferenceModel).where(
            SocialPreferenceModel.user_id == user.id,
            SocialPreferenceModel.gym_id == tenant_ctx.gym_id,
        )
    )
    prefs = result.scalar_one_or_none()

    if not prefs:
        # Return defaults
        return SocialPreferenceResponse(
            user_id=user.id,
            gym_id=tenant_ctx.gym_id,
            ranking_opt_in=False,
            share_opt_in=False,
            updated_at=datetime.utcnow().isoformat(),
        )

    return SocialPreferenceResponse(
        user_id=prefs.user_id,
        gym_id=prefs.gym_id,
        ranking_opt_in=prefs.ranking_opt_in,
        share_opt_in=prefs.share_opt_in,
        updated_at=prefs.updated_at.isoformat(),
    )


@router.put("/social/preferences", response_model=SocialPreferenceResponse)
async def update_social_preferences(
    body: SocialPreferenceUpdate,
    tenant_ctx: TenantContext = Depends(require_social_write),
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Update user's social preferences for the active gym."""
    result = await session.execute(
        select(SocialPreferenceModel).where(
            SocialPreferenceModel.user_id == user.id,
            SocialPreferenceModel.gym_id == tenant_ctx.gym_id,
        )
    )
    prefs = result.scalar_one_or_none()

    if prefs:
        if body.ranking_opt_in is not None:
            prefs.ranking_opt_in = body.ranking_opt_in
        if body.share_opt_in is not None:
            prefs.share_opt_in = body.share_opt_in
        prefs.updated_at = datetime.utcnow()
    else:
        prefs = SocialPreferenceModel(
            id=f"sp_{uuid.uuid4().hex[:12]}",
            user_id=user.id,
            gym_id=tenant_ctx.gym_id,
            ranking_opt_in=body.ranking_opt_in or False,
            share_opt_in=body.share_opt_in or False,
        )
        session.add(prefs)

    await session.commit()
    await session.refresh(prefs)

    return SocialPreferenceResponse(
        user_id=prefs.user_id,
        gym_id=prefs.gym_id,
        ranking_opt_in=prefs.ranking_opt_in,
        share_opt_in=prefs.share_opt_in,
        updated_at=prefs.updated_at.isoformat(),
    )


# ── Leaderboard (S3) ──


@router.get("/social/leaderboard", response_model=LeaderboardResponse)
async def get_leaderboard(
    period: str = Query("weekly", pattern="^(weekly|monthly)$"),
    scope: str = Query("gym", pattern="^(gym|global)$"),
    tenant_ctx: TenantContext = Depends(require_social_read),
    session: AsyncSession = Depends(get_session),
):
    """Get leaderboard for the active gym. Only opt-in users appear.

    V1 formula: score = min(total_volume_kg, CAP) for the period.
    """
    now = datetime.utcnow()
    if period == "weekly":
        cutoff = now - timedelta(days=now.weekday())  # Monday
    else:
        cutoff = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    # Check for existing snapshot first
    _ = await session.execute(
        select(LeaderboardSnapshotModel)
        .where(LeaderboardSnapshotModel.gym_id == tenant_ctx.gym_id)
        .where(LeaderboardSnapshotModel.period == period)
        .where(LeaderboardSnapshotModel.user_id == "opt-in")  # aggregate marker
        .order_by(LeaderboardSnapshotModel.created_at.desc())
        .limit(1)
    )
    # For V1, compute live (no snapshot caching yet)

    if scope == "global":
        active_users = (
            select(GymMembershipModel.user_id).where(GymMembershipModel.is_active == True).distinct().subquery()
        )
        opt_in_users = (
            select(SocialPreferenceModel.user_id)
            .where(SocialPreferenceModel.ranking_opt_in == True)
            .distinct()
            .subquery()
        )
        subquery = (
            select(
                UserModel.id.label("user_id"),
                UserModel.name.label("user_name"),
                func.coalesce(func.sum(WorkoutSessionModel.total_volume_kg), 0).label("total_volume"),
                func.count(WorkoutSessionModel.id).label("session_count"),
            )
            .join(active_users, active_users.c.user_id == UserModel.id)
            .join(opt_in_users, opt_in_users.c.user_id == UserModel.id)
            .outerjoin(
                WorkoutSessionModel,
                and_(
                    WorkoutSessionModel.user_id == UserModel.id,
                    WorkoutSessionModel.started_at >= cutoff,
                ),
            )
            .group_by(UserModel.id, UserModel.name)
            .subquery()
        )
    else:
        # Query: users who opted-in, ordered by capped volume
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
        .limit(10)
    )
    rows = result.all()

    entries = [
        LeaderboardEntry(
            position=i + 1,
            user_id=row.user_id,
            user_name=row.user_name,
            score=round(row.score, 1),
            volume_kg=round(row.volume_kg, 1),
            session_count=row.session_count,
        )
        for i, row in enumerate(rows)
    ]

    return LeaderboardResponse(
        gym_id=tenant_ctx.gym_id if scope == "gym" else "global",
        period=period,
        scope=scope,
        entries=entries,
        generated_at=now.isoformat(),
    )


# ── Moderation (S3) ──


@router.post("/social/moderation/reports", response_model=ContentReportResponse)
async def create_report(
    body: ContentReportCreate,
    tenant_ctx: TenantContext = Depends(require_social_write),
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Create a content moderation report."""
    report = ContentReportModel(
        id=f"rpt_{uuid.uuid4().hex[:12]}",
        reporter_user_id=user.id,
        reported_user_id=body.reported_user_id,
        gym_id=tenant_ctx.gym_id,
        content_type=body.content_type,
        content_id=body.content_id,
        reason=body.reason,
        description=body.description,
    )
    session.add(report)
    await session.commit()
    await session.refresh(report)

    logger.info("Report created: %s by user %s", report.id, user.id)

    return ContentReportResponse(
        id=report.id,
        reporter_user_id=report.reporter_user_id,
        reported_user_id=report.reported_user_id,
        gym_id=report.gym_id,
        content_type=report.content_type,
        reason=report.reason,
        description=report.description,
        status=report.status,
        created_at=report.created_at.isoformat(),
    )


@router.get("/social/moderation/reports", response_model=ModerationReportList)
async def list_reports(
    status: str | None = Query(None, description="Filter by status"),
    tenant_ctx: TenantContext = Depends(require_social_read),
    session: AsyncSession = Depends(get_session),
):
    """List content reports for the active gym."""
    query = select(ContentReportModel).where(ContentReportModel.gym_id == tenant_ctx.gym_id)

    if status:
        query = query.where(ContentReportModel.status == status)

    query = query.order_by(ContentReportModel.created_at.desc())
    result = await session.execute(query)
    reports = result.scalars().all()

    # Enrich with user names
    items = []
    for r in reports:
        reporter_result = await session.execute(select(UserModel.name).where(UserModel.id == r.reporter_user_id))
        reported_result = await session.execute(select(UserModel.name).where(UserModel.id == r.reported_user_id))
        reporter_name = reporter_result.scalar_one_or_none() or "Unknown"
        reported_name = reported_result.scalar_one_or_none() or "Unknown"

        items.append(
            ContentReportListItem(
                id=r.id,
                reported_user_name=reported_name,
                reporter_user_name=reporter_name,
                content_type=r.content_type,
                reason=r.reason,
                status=r.status,
                created_at=r.created_at.isoformat(),
            )
        )

    # Count pending
    pending_result = await session.execute(
        select(func.count(ContentReportModel.id))
        .where(ContentReportModel.gym_id == tenant_ctx.gym_id)
        .where(ContentReportModel.status == "pending")
    )
    pending_count = pending_result.scalar() or 0

    return ModerationReportList(reports=items, total=len(items), pending_count=pending_count)


@router.post("/social/moderation/reports/{report_id}/resolve")
async def resolve_report(
    report_id: str,
    body: ResolveReportRequest,
    tenant_ctx: TenantContext = Depends(require_moderation_write),
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Resolve a moderation report."""
    result = await session.execute(select(ContentReportModel).where(ContentReportModel.id == report_id))
    report = result.scalar_one_or_none()
    if not report:
        raise not_found_error("Report")

    if body.action not in ("resolved", "dismissed"):
        raise HTTPException(status_code=400, detail="Invalid action. Use 'resolved' or 'dismissed'")

    report.status = body.action
    report.resolution_notes = body.notes
    report.resolved_by = user.id
    report.resolved_at = datetime.utcnow()

    await session.commit()

    return {"success": True, "message": f"Report {report_id} marked as {body.action}"}
