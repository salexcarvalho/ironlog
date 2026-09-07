"""IronLog API — Management router for dashboard (multi-tenant + RBAC).

Sprint 1: Basic overview, members CRUD, gym creation
Sprint 2: Enhanced overview with chart data, member stats
Sprint 3: Social preferences, leaderboard, moderation
"""

import json
import uuid
from datetime import datetime, timedelta
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import and_, case, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.branding_values import normalize_hex_color, normalize_http_url
from app.core.consultation_status import (
    normalize_consultation_status,
    raw_consultation_statuses,
)
from app.core.database import get_session
from app.core.datetime_utils import utc_now_naive
from app.core.dependencies import get_current_user, require_superuser
from app.core.errors import ERROS_DE_STORAGE, not_found_error, storage_error, validation_error
from app.core.logger import logger
from app.core.seed_permissions import DEFAULT_PERMISSIONS, VALID_ROLES
from app.core.tenant import (
    TenantContext,
    get_tenant_context,
    require_branding_read,
    require_branding_write,
    require_consultations_read,
    require_exercises_delete,
    require_exercises_read,
    require_exercises_write,
    require_members_read,
    require_members_write,
    require_metrics_read,
    require_moderation_write,
    require_muscle_groups_read,
    require_muscle_groups_write,
    require_overview_read,
    require_permissions_delete,
    require_permissions_read,
    require_permissions_write,
    require_premium_read,
    require_privacy_read,
    require_privacy_write,
    require_ranking_write,
    require_referrals_read,
    require_social_read,
    require_social_write,
    require_templates_delete,
    require_templates_read,
    require_templates_write,
)
from app.core.uploads import IMAGE_TYPES, read_validated_image
from app.models.consultation import ConsultationMessageModel, ConsultationModel
from app.models.exercise import ExerciseModel, MuscleGroupModel
from app.models.gym import GymMembershipModel, GymModel, PermissionModel
from app.models.management import (
    ChallengeParticipantModel,
    GymAchievementModel,
    GymChallengeModel,
    GymSettingsModel,
    GymXPRuleModel,
)
from app.models.marketplace import ProfessionalProfileModel
from app.models.payment import InvoiceModel
from app.models.privacy import AuditLogModel, PrivacyRequestModel
from app.models.referral import ReferralClaimModel, ReferralCodeModel
from app.models.social import CommunityTemplateModel
from app.models.social_ranking import (
    ContentReportModel,
    LeaderboardSnapshotModel,
    SocialPreferenceModel,
)
from app.models.user import UserModel
from app.models.user_level import UserLevelModel
from app.models.workout import (
    WorkoutSessionExerciseModel,
    WorkoutSessionModel,
    WorkoutTemplateExerciseModel,
    WorkoutTemplateModel,
)

router = APIRouter()


# ── Pydantic Schemas ──


class GymResponse(BaseModel):
    id: str
    name: str
    slug: str
    status: str


class GymListResponse(BaseModel):
    gyms: list[GymResponse]


class MemberResponse(BaseModel):
    id: str
    user_id: str
    user_name: str
    email: str | None
    role: str
    is_active: bool
    total_workouts: int = 0
    last_workout_at: str | None = None
    created_at: str


class MemberUpdateRequest(BaseModel):
    role: str | None = None
    is_active: bool | None = None


class MemberCreateRequest(BaseModel):
    """Quem entrar na academia, e com qual papel.

    `email` é o caminho de quem opera pelo dashboard: quem matricula conhece o
    e-mail do aluno, não o id interno. `user_id` fica para integração.
    """

    email: str | None = None
    user_id: str | None = None
    role: str = "staff"


class MemberListResponse(BaseModel):
    members: list[MemberResponse]
    total: int
    page: int = 1
    page_size: int = 20
    total_pages: int = 1


# S2: Volume data point for weekly chart
class VolumeDataPoint(BaseModel):
    date: str
    total_volume_kg: float
    session_count: int


# S2: Enhanced overview response
class EnhancedOverviewResponse(BaseModel):
    gym: GymResponse
    total_members: int
    active_members: int
    total_workouts_this_week: int
    total_workouts_this_month: int
    no_show_rate: float
    weekly_volume: list[VolumeDataPoint]
    top_exercises: list[dict]
    timestamp: str


# S3: Social preferences
class SocialPreferenceResponse(BaseModel):
    user_id: str
    gym_id: str
    ranking_opt_in: bool
    share_opt_in: bool
    updated_at: str


class SocialPreferenceUpdate(BaseModel):
    ranking_opt_in: bool | None = None
    share_opt_in: bool | None = None


# S3: Leaderboard entry
class LeaderboardEntry(BaseModel):
    position: int
    user_id: str
    user_name: str
    score: float
    volume_kg: float
    session_count: int


class LeaderboardResponse(BaseModel):
    gym_id: str
    period: str
    scope: str = "gym"
    entries: list[LeaderboardEntry]
    generated_at: str


# S3: Content report
class ContentReportCreate(BaseModel):
    reported_user_id: str
    content_type: str
    content_id: str
    reason: str
    description: str | None = None


class ContentReportResponse(BaseModel):
    id: str
    reporter_user_id: str
    reported_user_id: str
    gym_id: str
    content_type: str
    reason: str
    description: str | None
    status: str
    created_at: str


class ContentReportListItem(BaseModel):
    id: str
    reported_user_name: str
    reporter_user_name: str
    content_type: str
    reason: str
    status: str
    created_at: str


class ModerationReportList(BaseModel):
    reports: list[ContentReportListItem]
    total: int
    pending_count: int


class ResolveReportRequest(BaseModel):
    action: str  # "resolved" | "dismissed"
    notes: str | None = None


# ── Gym Endpoints ──


@router.get("/management/gyms", response_model=GymListResponse)
async def list_user_gyms(
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """List all gyms the current user has access to."""
    if user.is_superuser:
        result = await session.execute(select(GymModel).where(GymModel.status == "active").order_by(GymModel.name))
        gym_rows = result.scalars().all()
        gyms = [GymResponse(id=gym.id, name=gym.name, slug=gym.slug, status=gym.status) for gym in gym_rows]
    else:
        result = await session.execute(
            select(GymMembershipModel, GymModel)
            .join(GymModel, GymMembershipModel.gym_id == GymModel.id)
            .where(GymMembershipModel.user_id == user.id)
            .where(GymMembershipModel.is_active.is_(True))
            .where(GymModel.status == "active")
            .order_by(GymModel.name)
        )
        rows = result.all()
        gyms = [GymResponse(id=gym.id, name=gym.name, slug=gym.slug, status=gym.status) for _, gym in rows]
    return {"gyms": gyms}


@router.post("/management/gyms", response_model=GymResponse)
async def create_gym(
    name: str = Query(..., min_length=2, max_length=200),
    slug: str = Query(..., min_length=2, max_length=100),
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Create a new gym and assign the creator as owner."""
    existing = await session.execute(select(GymModel).where(GymModel.slug == slug))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail=f"Slug '{slug}' is already taken")

    gym = GymModel(
        id=f"gym_{uuid.uuid4().hex[:12]}",
        name=name,
        slug=slug,
    )
    session.add(gym)

    membership = GymMembershipModel(
        id=f"gm_{uuid.uuid4().hex[:12]}",
        user_id=user.id,
        gym_id=gym.id,
        role="owner",
    )
    session.add(membership)

    await session.commit()
    await session.refresh(gym)

    logger.info("Gym created: %s (%s) by user %s", gym.name, gym.slug, user.id)

    return GymResponse(id=gym.id, name=gym.name, slug=gym.slug, status=gym.status)


# ── Enhanced Overview (S2) ──


@router.get("/management/overview", response_model=EnhancedOverviewResponse)
async def get_overview(
    tenant_ctx: TenantContext = Depends(require_overview_read),
    session: AsyncSession = Depends(get_session),
):
    """Get enhanced dashboard overview with chart data for the current gym."""
    now = utc_now_naive()
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    # Monday of current week — using timedelta to avoid negative day values
    # when the week spans across month boundaries (the previous implementation
    # called `replace(day=now.day - now.weekday())`, which raises ValueError
    # on the first weekdays of the month).
    week_start = today_start - timedelta(days=now.weekday())
    month_start = today_start.replace(day=1)

    # Total and active members
    members_result = await session.execute(
        select(
            func.count(GymMembershipModel.id),
            func.count(GymMembershipModel.id).filter(GymMembershipModel.is_active.is_(True)),
        ).where(GymMembershipModel.gym_id == tenant_ctx.gym_id)
    )
    total_members, active_members = members_result.one()

    # Workouts this week/month
    base_workout_query = (
        select(func.count(WorkoutSessionModel.id))
        .join(UserModel, WorkoutSessionModel.user_id == UserModel.id)
        .join(GymMembershipModel, UserModel.id == GymMembershipModel.user_id)
        .where(GymMembershipModel.gym_id == tenant_ctx.gym_id)
    )

    workouts_week_result = await session.execute(base_workout_query.where(WorkoutSessionModel.started_at >= week_start))
    workouts_week = workouts_week_result.scalar() or 0

    workouts_month_result = await session.execute(
        base_workout_query.where(WorkoutSessionModel.started_at >= month_start)
    )
    workouts_month = workouts_month_result.scalar() or 0

    # No-show rate
    active_with_workout = await session.execute(
        select(func.count(func.distinct(WorkoutSessionModel.user_id)))
        .join(UserModel, WorkoutSessionModel.user_id == UserModel.id)
        .join(GymMembershipModel, UserModel.id == GymMembershipModel.user_id)
        .where(GymMembershipModel.gym_id == tenant_ctx.gym_id)
        .where(GymMembershipModel.is_active.is_(True))
        .where(WorkoutSessionModel.started_at >= week_start)
    )
    active_with_workout_count = active_with_workout.scalar() or 0
    no_show_rate = 1.0 - (active_with_workout_count / max(active_members, 1))

    # S2: Weekly volume chart data (last 7 days)
    seven_days_ago = now - timedelta(days=7)
    volume_result = await session.execute(
        select(
            func.date(WorkoutSessionModel.started_at).label("workout_date"),
            func.sum(WorkoutSessionModel.total_volume_kg).label("total_volume"),
            func.count(WorkoutSessionModel.id).label("session_count"),
        )
        .join(UserModel, WorkoutSessionModel.user_id == UserModel.id)
        .join(GymMembershipModel, UserModel.id == GymMembershipModel.user_id)
        .where(GymMembershipModel.gym_id == tenant_ctx.gym_id)
        .where(WorkoutSessionModel.started_at >= seven_days_ago)
        .group_by(func.date(WorkoutSessionModel.started_at))
        .order_by(func.date(WorkoutSessionModel.started_at))
    )
    volume_rows = volume_result.all()

    # Fill gaps with zero days
    volume_map = {str(row.workout_date): row for row in volume_rows}
    weekly_volume: list[VolumeDataPoint] = []
    for i in range(7, 0, -1):
        day = (now - timedelta(days=i - 1)).date()
        row = volume_map.get(str(day))
        weekly_volume.append(
            VolumeDataPoint(
                date=str(day),
                total_volume_kg=round(float(row.total_volume), 1) if row else 0.0,
                session_count=row.session_count if row else 0,
            )
        )

    # S2: Top exercises this week (by frequency across sessions)
    top_exercises_result = await session.execute(
        select(
            ExerciseModel.name.label("label"),
            func.count(func.distinct(WorkoutSessionExerciseModel.session_id)).label("value"),
        )
        .join(
            WorkoutSessionExerciseModel,
            WorkoutSessionExerciseModel.exercise_id == ExerciseModel.id,
        )
        .join(
            WorkoutSessionModel,
            WorkoutSessionModel.id == WorkoutSessionExerciseModel.session_id,
        )
        .join(UserModel, WorkoutSessionModel.user_id == UserModel.id)
        .join(GymMembershipModel, UserModel.id == GymMembershipModel.user_id)
        .where(GymMembershipModel.gym_id == tenant_ctx.gym_id)
        .where(WorkoutSessionModel.started_at >= week_start)
        .group_by(ExerciseModel.id, ExerciseModel.name)
        .order_by(func.count(func.distinct(WorkoutSessionExerciseModel.session_id)).desc())
        .limit(5)
    )

    top_exercises = [{"label": row.label, "value": int(row.value)} for row in top_exercises_result.all()]

    return EnhancedOverviewResponse(
        gym=GymResponse(
            id=tenant_ctx.gym.id,
            name=tenant_ctx.gym.name,
            slug=tenant_ctx.gym.slug,
            status=tenant_ctx.gym.status,
        ),
        total_members=total_members,
        active_members=active_members,
        total_workouts_this_week=workouts_week,
        total_workouts_this_month=workouts_month,
        no_show_rate=round(no_show_rate, 3),
        weekly_volume=weekly_volume,
        top_exercises=top_exercises,
        timestamp=now.isoformat(),
    )


# ── Member Endpoints ──


@router.get(
    "/management/gyms/{gym_id}/members",
    response_model=MemberListResponse,
)
async def list_members(
    gym_id: str,
    role: str | None = Query(None, description="Filter by role"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=50),
    tenant_ctx: TenantContext = Depends(require_members_read),
    session: AsyncSession = Depends(get_session),
):
    """List all members of the specified gym with optional filters."""
    if gym_id != tenant_ctx.gym_id:
        raise HTTPException(status_code=403, detail="Gym ID mismatch")

    base_query = (
        select(GymMembershipModel, UserModel.name, UserModel.email)
        .join(UserModel, GymMembershipModel.user_id == UserModel.id)
        .where(GymMembershipModel.gym_id == gym_id)
    )

    if role:
        base_query = base_query.where(GymMembershipModel.role == role)

    total_result = await session.execute(select(func.count()).select_from(base_query.subquery()))
    total = int(total_result.scalar() or 0)

    offset = (page - 1) * page_size
    paged_query = base_query.order_by(GymMembershipModel.created_at.desc()).offset(offset).limit(page_size)
    result = await session.execute(paged_query)
    rows = result.all()

    user_ids = [m.user_id for m, _, _ in rows]
    stats_by_user: dict[str, tuple[int, datetime | None]] = {}
    if user_ids:
        stats_result = await session.execute(
            select(
                WorkoutSessionModel.user_id,
                func.count(WorkoutSessionModel.id),
                func.max(WorkoutSessionModel.started_at),
            )
            .where(WorkoutSessionModel.user_id.in_(user_ids))
            .group_by(WorkoutSessionModel.user_id)
        )
        stats_by_user = {row[0]: (int(row[1] or 0), row[2]) for row in stats_result.all()}

    members = []
    for m, name, email in rows:
        total_workouts, last_workout = stats_by_user.get(m.user_id, (0, None))

        members.append(
            MemberResponse(
                id=m.id,
                user_id=m.user_id,
                user_name=name or "Unknown",
                email=email,
                role=m.role,
                is_active=m.is_active,
                total_workouts=total_workouts,
                last_workout_at=last_workout.isoformat() if last_workout else None,
                created_at=m.created_at.isoformat(),
            )
        )

    total_pages = max(1, (total + page_size - 1) // page_size)
    return MemberListResponse(
        members=members,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.patch(
    "/management/gyms/{gym_id}/members/{membership_id}",
    response_model=MemberResponse,
)
async def update_member(
    gym_id: str,
    membership_id: str,
    body: MemberUpdateRequest,
    tenant_ctx: TenantContext = Depends(require_members_write),
    session: AsyncSession = Depends(get_session),
):
    """Update a gym member's role or active status."""
    if gym_id != tenant_ctx.gym_id:
        raise HTTPException(status_code=403, detail="Gym ID mismatch")

    result = await session.execute(
        select(GymMembershipModel).where(
            GymMembershipModel.id == membership_id,
            GymMembershipModel.gym_id == gym_id,
        )
    )
    membership = result.scalar_one_or_none()
    if not membership:
        raise not_found_error("Membership")

    if body.role is not None:
        if body.role not in VALID_ROLES:
            raise validation_error(f"Papel inválido: {body.role}. Use um de: {', '.join(sorted(VALID_ROLES))}.")
        membership.role = body.role
    if body.is_active is not None:
        membership.is_active = body.is_active
    membership.updated_at = utc_now_naive()

    await session.commit()
    await session.refresh(membership)

    user_result = await session.execute(
        select(UserModel.name, UserModel.email).where(UserModel.id == membership.user_id)
    )
    user_row = user_result.one()

    return MemberResponse(
        id=membership.id,
        user_id=membership.user_id,
        user_name=user_row.name or "Unknown",
        email=user_row.email,
        role=membership.role,
        is_active=membership.is_active,
        created_at=membership.created_at.isoformat(),
    )


@router.post(
    "/management/gyms/{gym_id}/members",
    response_model=MemberResponse,
    status_code=201,
)
async def create_member(
    gym_id: str,
    body: MemberCreateRequest,
    tenant_ctx: TenantContext = Depends(require_members_write),
    session: AsyncSession = Depends(get_session),
):
    """Matricula um usuário existente na academia ativa.

    Não havia como fazer isto. `POST /management/gyms` cria a associação de quem
    cria a academia, e mais nada no sistema inseria linha em `gym_memberships` —
    este caminho só tinha `GET` e `PATCH`, então a tentativa voltava 405.

    Sem vínculo, `get_tenant_context` recusa a requisição inteira: o aluno
    recém-cadastrado no app white-label da academia levava 403 em ranking,
    preferências sociais e permissões, mandando o `X-Gym-Id` que o próprio app
    traz embutido. E `PDR.md` FR-092 ("profissional pode operar em múltiplas
    academias") ficava fora de alcance: o único vínculo obtenível era o de dono
    de uma academia recém-criada.

    Quem já esteve na academia e saiu volta pelo mesmo vínculo, reativado. Criar
    outra linha deixaria duas para o mesmo par usuário/academia, e
    `get_tenant_context` lê uma só — qual delas vale passaria a depender da
    ordem do banco.
    """
    if gym_id != tenant_ctx.gym_id:
        raise HTTPException(status_code=403, detail="Gym ID mismatch")

    if body.role not in VALID_ROLES:
        raise validation_error(f"Papel inválido: {body.role}. Use um de: {', '.join(sorted(VALID_ROLES))}.")

    email = (body.email or "").strip().lower()
    user_id = (body.user_id or "").strip()
    if not email and not user_id:
        raise validation_error("Informe `email` ou `user_id` de quem será matriculado.")

    consulta = select(UserModel)
    consulta = consulta.where(UserModel.id == user_id) if user_id else consulta.where(UserModel.email == email)
    usuario = (await session.execute(consulta)).scalar_one_or_none()
    if not usuario:
        raise not_found_error("User")

    existente = (
        await session.execute(
            select(GymMembershipModel).where(
                GymMembershipModel.user_id == usuario.id,
                GymMembershipModel.gym_id == gym_id,
            )
        )
    ).scalar_one_or_none()

    if existente is not None and existente.is_active:
        raise HTTPException(status_code=409, detail="User is already a member of this gym")

    reativado = existente is not None
    if existente is not None:
        existente.is_active = True
        existente.role = body.role
        existente.updated_at = utc_now_naive()
        membership = existente
    else:
        membership = GymMembershipModel(
            id=f"mb_{uuid.uuid4().hex[:12]}",
            user_id=usuario.id,
            gym_id=gym_id,
            role=body.role,
        )
        session.add(membership)

    # Dar acesso ao dado de uma academia é ação crítica de gestão (FR-096).
    await _write_audit_log(
        session,
        actor_user_id=_ator(tenant_ctx),
        gym_id=gym_id,
        resource_type="gym_membership",
        action="create",
        resource_id=membership.id,
        payload={"user_id": usuario.id, "role": body.role, "reativado": reativado},
    )

    await session.commit()
    await session.refresh(membership)

    return MemberResponse(
        id=membership.id,
        user_id=membership.user_id,
        user_name=usuario.name or "Unknown",
        email=usuario.email,
        role=membership.role,
        is_active=membership.is_active,
        created_at=membership.created_at.isoformat(),
    )


# ── Social Preferences (S3) ──


@router.get("/social/preferences", response_model=SocialPreferenceResponse)
async def get_social_preferences(
    # Basta ser membro da academia: a linha lida é a do próprio usuário, e o
    # `social:read` que estava aqui é permissão de gestão. Ver a nota em
    # `update_social_preferences`.
    tenant_ctx: TenantContext = Depends(get_tenant_context),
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
            updated_at=utc_now_naive().isoformat(),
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
    # Esta rota grava o consentimento **do próprio** usuário (`user_id ==
    # user.id`, logo abaixo), e estava atrás de `social:write` — permissão de
    # gestão que só `owner`, `manager` e `professional` têm. Na prática o membro
    # comum da academia (`staff`) enxergava a própria preferência e não podia
    # mudá-la: não conseguia entrar no ranking nem, o que é pior, sair dele.
    # `PDR.md` FR-093 exige consentimento explícito do usuário, e a LGPD exige
    # que retirar seja tão fácil quanto dar.
    #
    # Trocar por `get_tenant_context` não abre nada: continua sendo preciso ser
    # membro da academia ativa, e ninguém alcança a linha de outra pessoa. Mesmo
    # desenho de `get_my_permissions`, que também responde sobre quem chama.
    tenant_ctx: TenantContext = Depends(get_tenant_context),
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
        prefs.updated_at = utc_now_naive()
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


LEADERBOARD_CAP_KG = 50_000  # Volume cap to prevent score distortion


def _leaderboard_score(total_volume_column):
    """Volume limitado pelo teto do ranking, como coluna rotulada `score`.

    Estava duplicado no ranking e no gerador de snapshots, e as duas cópias
    carregavam os mesmos dois defeitos: `func.least()` não existe em SQLite —
    o banco de desenvolvimento e de teste, o que escondia o problema — e
    `subquery.c.score` levanta KeyError, porque `score` é rótulo do SELECT
    externo e não coluna da subquery. `CASE` é portável nos três bancos, e ter
    um helper só impede as cópias de divergirem de novo.
    """
    return case(
        (total_volume_column > LEADERBOARD_CAP_KG, LEADERBOARD_CAP_KG),
        else_=total_volume_column,
    ).label("score")


def _period_start(period: str, now: datetime) -> datetime:
    """Início do período de ranking: segunda-feira ou dia 1, sempre à meia-noite.

    O reset de hora não é detalhe. Sem ele o corte semanal virava "hoje neste
    horário, N dias atrás": na segunda-feira `weekday()` é 0 e o corte caía no
    instante da consulta, deixando o ranking vazio o dia inteiro; nos demais
    dias, os treinos da manhã de segunda ficavam de fora. O corte mensal já
    fazia o reset, e a divergência entre os dois passou despercebida porque
    estavam em funções diferentes.
    """
    start = now - timedelta(days=now.weekday()) if period == "weekly" else now.replace(day=1)
    return start.replace(hour=0, minute=0, second=0, microsecond=0)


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
    now = utc_now_naive()
    cutoff = _period_start(period, now)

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
            select(GymMembershipModel.user_id).where(GymMembershipModel.is_active.is_(True)).distinct().subquery()
        )
        opt_in_users = (
            select(SocialPreferenceModel.user_id)
            .where(SocialPreferenceModel.ranking_opt_in.is_(True))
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
            .where(GymMembershipModel.is_active.is_(True))
            .where(SocialPreferenceModel.ranking_opt_in.is_(True))
            .group_by(UserModel.id, UserModel.name)
            .subquery()
        )

    score_column = _leaderboard_score(subquery.c.total_volume)
    result = await session.execute(
        select(
            subquery.c.user_id,
            subquery.c.user_name,
            score_column,
            subquery.c.total_volume.label("volume_kg"),
            subquery.c.session_count,
        )
        .order_by(score_column.desc())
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
    report.resolved_at = utc_now_naive()

    await session.commit()

    return {"success": True, "message": f"Report {report_id} marked as {body.action}"}


# ── Privacy / LGPD (S4) ──


SLA_DAYS_STANDARD = 15  # Standard SLA for privacy requests
SLA_DAYS_COMPLEX = 30  # Extended SLA for complex cases


class PrivacyRequestCreate(BaseModel):
    request_type: str  # "access" | "correction" | "deletion" | "portability" | "anonymization"
    details: str | None = None


class PrivacyRequestResponse(BaseModel):
    id: str
    user_id: str
    request_type: str
    status: str
    sla_due_at: str
    created_at: str
    processed_at: str | None = None


class PrivacyRequestListResponse(BaseModel):
    requests: list[dict]
    total: int
    pending_count: int
    overdue_count: int


class ProcessPrivacyRequest(BaseModel):
    action: str  # "processing" | "completed" | "rejected"
    data_payload: str | None = None
    rejection_reason: str | None = None


class AuditLogResponse(BaseModel):
    id: str
    actor_user_id: str | None
    resource_type: str
    action: str
    resource_id: str | None
    created_at: str
    ip_address: str | None


class AuditLogListResponse(BaseModel):
    logs: list[AuditLogResponse]
    total: int


class PrivacyExportResponse(BaseModel):
    request_id: str
    request_type: str
    generated_at: str
    payload: dict


async def _write_audit_log(
    session: AsyncSession,
    actor_user_id: str | None,
    gym_id: str | None,
    resource_type: str,
    action: str,
    resource_id: str | None = None,
    payload: dict | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> None:
    """Write an immutable audit log entry."""
    import json

    log = AuditLogModel(
        id=f"audit_{uuid.uuid4().hex[:12]}",
        actor_user_id=actor_user_id,
        gym_id=gym_id,
        resource_type=resource_type,
        action=action,
        resource_id=resource_id,
        payload=json.dumps(payload) if payload else None,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    session.add(log)


def _ator(tenant_ctx: TenantContext) -> str | None:
    """Quem está por trás da requisição, para o log de auditoria (`PDR.md` FR-096)."""
    return tenant_ctx.membership.user_id if tenant_ctx.membership else None


async def _build_privacy_export_payload(
    session: AsyncSession,
    request: PrivacyRequestModel,
) -> dict:
    """Build user data payload for access/portability requests."""
    user_result = await session.execute(select(UserModel).where(UserModel.id == request.user_id))
    user = user_result.scalar_one_or_none()
    if not user:
        return {
            "user": {"id": request.user_id, "status": "not_found"},
            "workouts": {"total_sessions": 0, "total_volume_kg": 0.0},
            "generated_at": utc_now_naive().isoformat(),
        }

    workouts_result = await session.execute(
        select(
            func.count(WorkoutSessionModel.id),
            func.coalesce(func.sum(WorkoutSessionModel.total_volume_kg), 0.0),
            func.max(WorkoutSessionModel.started_at),
        ).where(WorkoutSessionModel.user_id == request.user_id)
    )
    total_sessions, total_volume_kg, last_workout_at = workouts_result.one()

    return {
        "user": {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "avatar_url": user.avatar_url,
            "weekly_goal": user.weekly_goal,
            "unit_system": user.unit_system,
            "is_premium": user.is_premium,
            "created_at": user.created_at.isoformat(),
        },
        "workouts": {
            "total_sessions": int(total_sessions or 0),
            "total_volume_kg": float(total_volume_kg or 0.0),
            "last_workout_at": last_workout_at.isoformat() if last_workout_at else None,
        },
        "request": {
            "id": request.id,
            "type": request.request_type,
            "created_at": request.created_at.isoformat(),
            "processed_at": request.processed_at.isoformat() if request.processed_at else None,
        },
        "generated_at": utc_now_naive().isoformat(),
    }


@router.post("/privacy/requests", response_model=PrivacyRequestResponse)
async def create_privacy_request(
    body: PrivacyRequestCreate,
    http_request: Request,
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Create a new LGPD privacy request (data subject right)."""
    if body.request_type not in ("access", "correction", "deletion", "portability", "anonymization"):
        raise HTTPException(status_code=400, detail="Invalid request type")

    sla_due = utc_now_naive() + timedelta(days=SLA_DAYS_STANDARD)

    gym_id = http_request.headers.get("X-Gym-Id")
    if gym_id:
        membership_result = await session.execute(
            select(GymMembershipModel).where(
                GymMembershipModel.user_id == user.id,
                GymMembershipModel.gym_id == gym_id,
                GymMembershipModel.is_active.is_(True),
            )
        )
        if membership_result.scalar_one_or_none() is None:
            raise HTTPException(status_code=403, detail="Gym ID mismatch")

    privacy_request = PrivacyRequestModel(
        id=f"pr_{uuid.uuid4().hex[:12]}",
        user_id=user.id,
        gym_id=gym_id,
        request_type=body.request_type,
        details=body.details,
        sla_due_at=sla_due,
    )
    session.add(privacy_request)

    # Audit
    await _write_audit_log(
        session,
        user.id,
        gym_id,
        "privacy_request",
        "create",
        privacy_request.id,
        {"request_type": body.request_type, "details": body.details},
    )

    await session.commit()
    await session.refresh(privacy_request)

    return PrivacyRequestResponse(
        id=privacy_request.id,
        user_id=privacy_request.user_id,
        request_type=privacy_request.request_type,
        status=privacy_request.status,
        sla_due_at=privacy_request.sla_due_at.isoformat(),
        created_at=privacy_request.created_at.isoformat(),
        processed_at=None,
    )


@router.get("/privacy/requests", response_model=PrivacyRequestListResponse)
async def list_privacy_requests(
    status_filter: str | None = Query(None, description="Filter by status"),
    tenant_ctx: TenantContext = Depends(require_privacy_read),
    session: AsyncSession = Depends(get_session),
):
    """List privacy requests for the active gym."""
    query = select(PrivacyRequestModel).where(PrivacyRequestModel.gym_id == tenant_ctx.gym_id)

    if status_filter:
        query = query.where(PrivacyRequestModel.status == status_filter)

    query = query.order_by(PrivacyRequestModel.created_at.desc())
    result = await session.execute(query)
    requests = result.scalars().all()

    now = utc_now_naive()
    overdue_count = sum(1 for r in requests if r.status not in ("completed", "rejected") and r.sla_due_at < now)
    pending_count = sum(1 for r in requests if r.status == "pending")

    items = []
    for r in requests:
        user_result = await session.execute(select(UserModel.name).where(UserModel.id == r.user_id))
        user_name = user_result.scalar_one_or_none() or "Unknown"
        items.append(
            {
                "id": r.id,
                "user_id": r.user_id,
                "user_name": user_name,
                "request_type": r.request_type,
                "status": r.status,
                "sla_due_at": r.sla_due_at.isoformat(),
                "created_at": r.created_at.isoformat(),
                "is_overdue": r.sla_due_at < now and r.status not in ("completed", "rejected"),
            }
        )

    return PrivacyRequestListResponse(
        requests=items,
        total=len(items),
        pending_count=pending_count,
        overdue_count=overdue_count,
    )


@router.post("/privacy/requests/{request_id}/process")
async def process_privacy_request(
    request_id: str,
    body: ProcessPrivacyRequest,
    tenant_ctx: TenantContext = Depends(require_privacy_write),
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Process a privacy request: mark as processing/completed/rejected."""
    if body.action not in ("processing", "completed", "rejected"):
        raise HTTPException(status_code=400, detail="Invalid action")

    result = await session.execute(select(PrivacyRequestModel).where(PrivacyRequestModel.id == request_id))
    pr = result.scalar_one_or_none()
    if not pr:
        raise not_found_error("Privacy request")
    if pr.gym_id and pr.gym_id != tenant_ctx.gym_id:
        raise HTTPException(status_code=403, detail="Gym ID mismatch")

    pr.status = body.action
    pr.processed_by = user.id
    pr.processed_at = utc_now_naive()
    pr.updated_at = utc_now_naive()

    if body.data_payload:
        pr.data_payload = body.data_payload
    if body.rejection_reason:
        pr.rejection_reason = body.rejection_reason
    if body.action == "completed" and pr.request_type in ("access", "portability") and not pr.data_payload:
        payload = await _build_privacy_export_payload(session, pr)
        pr.data_payload = json.dumps(payload, ensure_ascii=False)

    # Audit
    await _write_audit_log(
        session,
        user.id,
        tenant_ctx.gym_id,
        "privacy_request",
        f"process_{body.action}",
        request_id,
        {"rejection_reason": body.rejection_reason},
    )

    await session.commit()

    return {"success": True, "message": f"Privacy request {request_id} marked as {body.action}"}


@router.get("/privacy/requests/{request_id}/export", response_model=PrivacyExportResponse)
async def export_privacy_request(
    request_id: str,
    tenant_ctx: TenantContext = Depends(require_privacy_read),
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Export payload for a completed access/portability privacy request."""
    result = await session.execute(select(PrivacyRequestModel).where(PrivacyRequestModel.id == request_id))
    pr = result.scalar_one_or_none()
    if not pr:
        raise not_found_error("Privacy request")
    if pr.gym_id and pr.gym_id != tenant_ctx.gym_id:
        raise HTTPException(status_code=403, detail="Gym ID mismatch")
    if pr.status != "completed":
        raise HTTPException(status_code=400, detail="Privacy request must be completed")
    if pr.request_type not in ("access", "portability"):
        raise HTTPException(status_code=400, detail="Export is available only for access/portability")

    if pr.data_payload:
        try:
            payload = json.loads(pr.data_payload)
        except json.JSONDecodeError:
            payload = {"raw_payload": pr.data_payload}
    else:
        payload = await _build_privacy_export_payload(session, pr)
        pr.data_payload = json.dumps(payload, ensure_ascii=False)
        pr.updated_at = utc_now_naive()

    await _write_audit_log(
        session,
        actor_user_id=user.id,
        gym_id=tenant_ctx.gym_id,
        resource_type="privacy_request",
        action="export",
        resource_id=request_id,
        payload={"request_type": pr.request_type},
    )
    await session.commit()

    return PrivacyExportResponse(
        request_id=pr.id,
        request_type=pr.request_type,
        generated_at=utc_now_naive().isoformat(),
        payload=payload,
    )


@router.get("/privacy/audit-logs", response_model=AuditLogListResponse)
async def list_audit_logs(
    resource_type: str | None = Query(None),
    action_filter: str | None = Query(None),
    limit: int = Query(50, le=200),
    tenant_ctx: TenantContext = Depends(require_privacy_read),
    session: AsyncSession = Depends(get_session),
):
    """List audit logs for the active gym (immutable trail)."""
    query = select(AuditLogModel).where(AuditLogModel.gym_id == tenant_ctx.gym_id)

    if resource_type:
        query = query.where(AuditLogModel.resource_type == resource_type)
    if action_filter:
        query = query.where(AuditLogModel.action == action_filter)

    query = query.order_by(AuditLogModel.created_at.desc()).limit(limit)
    result = await session.execute(query)
    logs = result.scalars().all()

    items = [
        AuditLogResponse(
            id=log.id,
            actor_user_id=log.actor_user_id,
            resource_type=log.resource_type,
            action=log.action,
            resource_id=log.resource_id,
            created_at=log.created_at.isoformat(),
            ip_address=log.ip_address,
        )
        for log in logs
    ]

    return AuditLogListResponse(logs=items, total=len(items))


# ── Agenda / Consultation Slots (S5) ──


class ConsultationSlotResponse(BaseModel):
    id: str
    professional_user_id: str
    professional_name: str
    gym_id: str
    starts_at: str
    duration_minutes: int
    status: str
    booked_by: str | None = None


class ConsultationSlotCreate(BaseModel):
    professional_user_id: str
    starts_at: str  # ISO format
    duration_minutes: int = 60


class ConsultationStatsResponse(BaseModel):
    total_slots: int
    booked_slots: int
    cancelled_slots: int
    no_show_rate: float
    upcoming_slots: int


@router.get("/management/consultations/slots")
async def list_slots(
    status_filter: str | None = Query(None),
    tenant_ctx: TenantContext = Depends(require_consultations_read),
    session: AsyncSession = Depends(get_session),
):
    """List consultation slots for the active gym.

    Uses `scheduled_at` as canonical datetime and keeps `starts_at` in response
    for dashboard compatibility.
    """

    query = select(ConsultationModel).where(
        ConsultationModel.professional_user_id.in_(
            select(GymMembershipModel.user_id).where(
                GymMembershipModel.gym_id == tenant_ctx.gym_id,
                GymMembershipModel.is_active.is_(True),
            )
        )
    )

    if status_filter:
        # `confirmed` tinha um ramo próprio porque era o único cujos apelidos
        # alguém havia escrito à mão. Com o mapa reverso, todo canônico tem.
        normalized_filter = normalize_consultation_status(status_filter)
        query = query.where(ConsultationModel.status.in_(raw_consultation_statuses(normalized_filter)))

    query = query.order_by(ConsultationModel.scheduled_at.desc().nullslast()).limit(50)
    result = await session.execute(query)
    slots = result.scalars().all()

    items = []
    for s in slots:
        user_result = await session.execute(select(UserModel.name).where(UserModel.id == s.professional_user_id))
        prof_name = user_result.scalar_one_or_none() or "Unknown"
        items.append(
            ConsultationSlotResponse(
                id=s.id,
                professional_user_id=s.professional_user_id,
                professional_name=prof_name,
                gym_id=tenant_ctx.gym_id,
                starts_at=(s.scheduled_at or s.created_at).isoformat(),
                duration_minutes=60,
                status=normalize_consultation_status(s.status),
                booked_by=s.client_user_id,
            )
        )

    return {"slots": items, "total": len(items)}


@router.get("/management/consultations/stats", response_model=ConsultationStatsResponse)
async def get_consultation_stats(
    tenant_ctx: TenantContext = Depends(require_consultations_read),
    session: AsyncSession = Depends(get_session),
):
    """Get consultation statistics: total, booked, cancelled, no-show rate."""

    now = utc_now_naive()

    # Total slots for gym professionals
    total_result = await session.execute(
        select(func.count(ConsultationModel.id)).where(
            ConsultationModel.professional_user_id.in_(
                select(GymMembershipModel.user_id).where(
                    GymMembershipModel.gym_id == tenant_ctx.gym_id,
                    GymMembershipModel.is_active.is_(True),
                )
            )
        )
    )
    total_slots = total_result.scalar() or 0

    # Booked
    booked_result = await session.execute(
        select(func.count(ConsultationModel.id)).where(
            ConsultationModel.professional_user_id.in_(
                select(GymMembershipModel.user_id).where(
                    GymMembershipModel.gym_id == tenant_ctx.gym_id,
                    GymMembershipModel.is_active.is_(True),
                )
            ),
            ConsultationModel.status.in_(raw_consultation_statuses("confirmed")),
        )
    )
    booked_slots = booked_result.scalar() or 0

    # Cancelled
    cancelled_result = await session.execute(
        select(func.count(ConsultationModel.id)).where(
            ConsultationModel.professional_user_id.in_(
                select(GymMembershipModel.user_id).where(
                    GymMembershipModel.gym_id == tenant_ctx.gym_id,
                    GymMembershipModel.is_active.is_(True),
                )
            ),
            ConsultationModel.status.in_(raw_consultation_statuses("cancelled")),
        )
    )
    cancelled_slots = cancelled_result.scalar() or 0

    # No-show: past confirmed slots with no message activity.
    past_confirmed_result = await session.execute(
        select(func.count(ConsultationModel.id)).where(
            ConsultationModel.professional_user_id.in_(
                select(GymMembershipModel.user_id).where(
                    GymMembershipModel.gym_id == tenant_ctx.gym_id,
                    GymMembershipModel.is_active.is_(True),
                )
            ),
            ConsultationModel.status.in_(raw_consultation_statuses("confirmed")),
            ConsultationModel.scheduled_at.is_not(None),
            ConsultationModel.scheduled_at < now,
        )
    )
    past_confirmed = past_confirmed_result.scalar() or 0

    # Approximate no-show rate: confirmed but no messages
    from app.models.consultation import ConsultationMessageModel

    no_show_result = await session.execute(
        select(func.count(func.distinct(ConsultationMessageModel.consultation_id))).where(
            ConsultationMessageModel.consultation_id.in_(
                select(ConsultationModel.id).where(
                    ConsultationModel.professional_user_id.in_(
                        select(GymMembershipModel.user_id).where(
                            GymMembershipModel.gym_id == tenant_ctx.gym_id,
                            GymMembershipModel.is_active.is_(True),
                        )
                    ),
                    ConsultationModel.status.in_(raw_consultation_statuses("confirmed")),
                    ConsultationModel.scheduled_at.is_not(None),
                    ConsultationModel.scheduled_at < now,
                )
            )
        )
    )
    had_messages = no_show_result.scalar() or 0
    no_shows = max(past_confirmed - had_messages, 0)
    no_show_rate = no_shows / max(past_confirmed, 1)

    # Upcoming
    upcoming_result = await session.execute(
        select(func.count(ConsultationModel.id)).where(
            ConsultationModel.professional_user_id.in_(
                select(GymMembershipModel.user_id).where(
                    GymMembershipModel.gym_id == tenant_ctx.gym_id,
                    GymMembershipModel.is_active.is_(True),
                )
            ),
            ConsultationModel.scheduled_at.is_not(None),
            ConsultationModel.scheduled_at > now,
            ConsultationModel.status.in_(raw_consultation_statuses("pending", "confirmed")),
        )
    )
    upcoming_slots = upcoming_result.scalar() or 0

    return ConsultationStatsResponse(
        total_slots=total_slots,
        booked_slots=booked_slots,
        cancelled_slots=cancelled_slots,
        no_show_rate=round(no_show_rate, 3),
        upcoming_slots=upcoming_slots,
    )


# =============================================================================
# S7: EXERCISES + MUSCLE GROUPS
# =============================================================================


class ExerciseResponse(BaseModel):
    id: str
    name: str
    muscle_group_id: str | None
    muscle_group_name: str | None
    modality: str
    tracking_type: str
    image_asset: str | None
    is_default: bool
    origin: str
    source_exercise_id: str | None = None
    created_at: str


class ExerciseCreate(BaseModel):
    name: str
    muscle_group_id: str | None = None
    modality: str = "strength"
    tracking_type: str = "strength"
    image_asset: str | None = None


class ExerciseUpdate(BaseModel):
    name: str | None = None
    muscle_group_id: str | None = None
    modality: str | None = None
    tracking_type: str | None = None
    image_asset: str | None = None


class ExerciseListResponse(BaseModel):
    items: list[ExerciseResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class ExerciseImageUploadResponse(BaseModel):
    image_url: str


class MuscleGroupResponse(BaseModel):
    id: str
    name: str
    color_hex: str
    exercise_count: int = 0


class MuscleGroupCreate(BaseModel):
    name: str
    color_hex: str = "#888888"


class MuscleGroupUpdate(BaseModel):
    name: str | None = None
    color_hex: str | None = None


def _muscle_group_visivel(tenant_ctx: TenantContext):
    """Grupo global (do catálogo) ou da própria academia."""
    return or_(
        MuscleGroupModel.gym_id.is_(None),
        MuscleGroupModel.gym_id == tenant_ctx.gym_id,
    )


def _exercicio_visivel(tenant_ctx: TenantContext, gym_user_ids):
    """Mesma regra que `list_exercises` usa para decidir o que a academia vê.

    Extraída para que a contagem por grupo muscular não vire uma segunda cópia
    da decisão — antes ela contava exercício de toda a plataforma, e uma
    academia lia pela contagem quantos exercícios as outras tinham.
    """
    return or_(
        ExerciseModel.is_default.is_(True),
        ExerciseModel.gym_id == tenant_ctx.gym_id,
        and_(
            ExerciseModel.is_default.is_(False),
            ExerciseModel.gym_id.is_(None),
            ExerciseModel.user_id.in_(gym_user_ids),
        ),
    )


@router.get("/management/muscle-groups", response_model=list[MuscleGroupResponse])
async def list_muscle_groups(
    tenant_ctx: TenantContext = Depends(require_muscle_groups_read),
    session: AsyncSession = Depends(get_session),
):
    """List muscle groups visible to the gym: global catalog + its own."""
    gym_user_ids = await _get_gym_user_ids(tenant_ctx, session)
    result = await session.execute(
        select(MuscleGroupModel).where(_muscle_group_visivel(tenant_ctx)).order_by(MuscleGroupModel.name)
    )
    groups = result.scalars().all()

    items = []
    for g in groups:
        count_result = await session.execute(
            select(func.count()).where(
                ExerciseModel.muscle_group_id == g.id,
                _exercicio_visivel(tenant_ctx, gym_user_ids),
            )
        )
        items.append(
            MuscleGroupResponse(
                id=g.id,
                name=g.name,
                color_hex=g.color_hex,
                exercise_count=count_result.scalar() or 0,
            )
        )
    return items


@router.post("/management/muscle-groups", response_model=MuscleGroupResponse)
async def create_muscle_group(
    body: MuscleGroupCreate,
    tenant_ctx: TenantContext = Depends(require_muscle_groups_write),
    session: AsyncSession = Depends(get_session),
):
    """Create a custom muscle group."""

    mg = MuscleGroupModel(
        id=f"mg_custom_{uuid.uuid4().hex[:8]}",
        name=body.name,
        color_hex=body.color_hex,
        gym_id=tenant_ctx.gym_id,
    )
    session.add(mg)
    await session.commit()
    await session.refresh(mg)

    return MuscleGroupResponse(id=mg.id, name=mg.name, color_hex=mg.color_hex)


@router.patch("/management/muscle-groups/{muscle_group_id}", response_model=MuscleGroupResponse)
async def update_muscle_group(
    muscle_group_id: str,
    body: MuscleGroupUpdate,
    tenant_ctx: TenantContext = Depends(require_muscle_groups_write),
    session: AsyncSession = Depends(get_session),
):
    """Update a muscle group owned by this gym.

    Grupo global do catálogo é somente leitura pela API: renomeá-lo mudava o
    nome para toda academia da plataforma. Grupo de outra academia responde
    404, não 403 — a existência dele não é assunto de quem perguntou.
    """
    result = await session.execute(
        select(MuscleGroupModel).where(
            MuscleGroupModel.id == muscle_group_id,
            MuscleGroupModel.gym_id == tenant_ctx.gym_id,
        )
    )
    mg = result.scalar_one_or_none()
    if not mg:
        raise not_found_error("Muscle group")

    if body.name is not None:
        mg.name = body.name
    if body.color_hex is not None:
        mg.color_hex = body.color_hex

    await session.commit()
    await session.refresh(mg)

    gym_user_ids = await _get_gym_user_ids(tenant_ctx, session)
    count_result = await session.execute(
        select(func.count()).where(
            ExerciseModel.muscle_group_id == mg.id,
            _exercicio_visivel(tenant_ctx, gym_user_ids),
        )
    )
    return MuscleGroupResponse(
        id=mg.id,
        name=mg.name,
        color_hex=mg.color_hex,
        exercise_count=count_result.scalar() or 0,
    )


def _exercise_origin(exercise: ExerciseModel) -> str:
    if exercise.is_default:
        return "global"
    if exercise.source_exercise_id:
        return "override"
    return "custom"


@router.get("/management/exercises", response_model=ExerciseListResponse)
async def list_exercises(
    muscle_group_id: str | None = Query(None),
    search: str | None = Query(None),
    origin: str | None = Query(None, pattern="^(global|custom|override)$"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=50),
    tenant_ctx: TenantContext = Depends(require_exercises_read),
    session: AsyncSession = Depends(get_session),
):
    """List exercises (global defaults + gym scoped custom/override) with pagination."""
    gym_user_ids = await _get_gym_user_ids(tenant_ctx, session)
    query = select(ExerciseModel).where(_exercicio_visivel(tenant_ctx, gym_user_ids))

    if muscle_group_id:
        query = query.where(ExerciseModel.muscle_group_id == muscle_group_id)
    if search:
        query = query.where(ExerciseModel.name.ilike(f"%{search}%"))
    if origin == "global":
        query = query.where(ExerciseModel.is_default.is_(True))
    elif origin == "override":
        query = query.where(
            and_(
                ExerciseModel.is_default.is_(False),
                ExerciseModel.source_exercise_id.is_not(None),
            )
        )
    elif origin == "custom":
        query = query.where(
            and_(
                ExerciseModel.is_default.is_(False),
                ExerciseModel.source_exercise_id.is_(None),
            )
        )

    total_result = await session.execute(select(func.count()).select_from(query.subquery()))
    total = int(total_result.scalar() or 0)

    offset = (page - 1) * page_size
    result = await session.execute(query.order_by(ExerciseModel.name).offset(offset).limit(page_size))
    exercises = list(result.scalars().all())

    # Fetch muscle group names
    mg_ids = [e.muscle_group_id for e in exercises if e.muscle_group_id]
    mg_names = {}
    if mg_ids:
        mg_result = await session.execute(
            select(MuscleGroupModel.id, MuscleGroupModel.name).where(MuscleGroupModel.id.in_(set(mg_ids)))
        )
        mg_names = dict(mg_result.all())

    items: list[ExerciseResponse] = []
    for e in exercises:
        items.append(
            ExerciseResponse(
                id=e.id,
                name=e.name,
                muscle_group_id=e.muscle_group_id,
                muscle_group_name=mg_names.get(e.muscle_group_id),
                modality=e.modality,
                tracking_type=e.tracking_type,
                image_asset=e.image_asset,
                is_default=e.is_default,
                origin=_exercise_origin(e),
                source_exercise_id=e.source_exercise_id,
                created_at=e.created_at.isoformat(),
            )
        )
    total_pages = max(1, (total + page_size - 1) // page_size)
    return ExerciseListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.post("/management/exercises", response_model=ExerciseResponse)
async def create_exercise(
    body: ExerciseCreate,
    tenant_ctx: TenantContext = Depends(require_exercises_write),
    session: AsyncSession = Depends(get_session),
):
    """Create a custom exercise for this gym."""

    ex = ExerciseModel(
        id=f"ex_custom_{uuid.uuid4().hex[:8]}",
        name=body.name,
        muscle_group_id=body.muscle_group_id,
        modality=body.modality,
        tracking_type=body.tracking_type,
        image_asset=body.image_asset,
        is_default=False,
        user_id=tenant_ctx.membership.user_id if tenant_ctx.membership else None,
        gym_id=tenant_ctx.gym_id,
    )
    session.add(ex)
    await session.commit()
    await session.refresh(ex)

    mg_name = None
    if ex.muscle_group_id:
        mg_result = await session.execute(
            select(MuscleGroupModel.name).where(MuscleGroupModel.id == ex.muscle_group_id)
        )
        mg_name = mg_result.scalar_one_or_none()

    return ExerciseResponse(
        id=ex.id,
        name=ex.name,
        muscle_group_id=ex.muscle_group_id,
        muscle_group_name=mg_name,
        modality=ex.modality,
        tracking_type=ex.tracking_type,
        image_asset=ex.image_asset,
        is_default=ex.is_default,
        origin=_exercise_origin(ex),
        source_exercise_id=ex.source_exercise_id,
        created_at=ex.created_at.isoformat(),
    )


@router.patch("/management/exercises/{exercise_id}", response_model=ExerciseResponse)
async def update_exercise(
    exercise_id: str,
    body: ExerciseUpdate,
    tenant_ctx: TenantContext = Depends(require_exercises_write),
    session: AsyncSession = Depends(get_session),
):
    """Update exercise. Global exercise edition creates gym override."""
    result = await session.execute(select(ExerciseModel).where(ExerciseModel.id == exercise_id))
    ex = result.scalar_one_or_none()
    if not ex:
        raise not_found_error("Exercise")

    is_gym_owned = ex.gym_id == tenant_ctx.gym_id or (
        ex.gym_id is None
        and ex.is_default is False
        and ex.user_id == (tenant_ctx.membership.user_id if tenant_ctx.membership else None)
    )
    if ex.is_default:
        override = ExerciseModel(
            id=f"ex_override_{uuid.uuid4().hex[:10]}",
            name=body.name if body.name is not None else ex.name,
            muscle_group_id=body.muscle_group_id if body.muscle_group_id is not None else ex.muscle_group_id,
            modality=body.modality if body.modality is not None else ex.modality,
            tracking_type=body.tracking_type if body.tracking_type is not None else ex.tracking_type,
            image_asset=body.image_asset if body.image_asset is not None else ex.image_asset,
            is_default=False,
            user_id=tenant_ctx.membership.user_id if tenant_ctx.membership else None,
            gym_id=tenant_ctx.gym_id,
            source_exercise_id=ex.id,
        )
        session.add(override)
        await session.commit()
        await session.refresh(override)
        ex = override
    elif is_gym_owned:
        if body.name is not None:
            ex.name = body.name
        if body.muscle_group_id is not None:
            ex.muscle_group_id = body.muscle_group_id
        if body.modality is not None:
            ex.modality = body.modality
        if body.tracking_type is not None:
            ex.tracking_type = body.tracking_type
        if body.image_asset is not None:
            ex.image_asset = body.image_asset
        await session.commit()
        await session.refresh(ex)
    else:
        raise HTTPException(status_code=403, detail="Exercise does not belong to current gym")

    mg_name = None
    if ex.muscle_group_id:
        mg_result = await session.execute(
            select(MuscleGroupModel.name).where(MuscleGroupModel.id == ex.muscle_group_id)
        )
        mg_name = mg_result.scalar_one_or_none()

    return ExerciseResponse(
        id=ex.id,
        name=ex.name,
        muscle_group_id=ex.muscle_group_id,
        muscle_group_name=mg_name,
        modality=ex.modality,
        tracking_type=ex.tracking_type,
        image_asset=ex.image_asset,
        is_default=ex.is_default,
        origin=_exercise_origin(ex),
        source_exercise_id=ex.source_exercise_id,
        created_at=ex.created_at.isoformat(),
    )


@router.post("/management/exercises/{exercise_id}/override", response_model=ExerciseResponse)
async def override_exercise(
    exercise_id: str,
    body: ExerciseUpdate,
    tenant_ctx: TenantContext = Depends(require_exercises_write),
    session: AsyncSession = Depends(get_session),
):
    """Explicitly create gym override from a global exercise."""
    result = await session.execute(select(ExerciseModel).where(ExerciseModel.id == exercise_id))
    base = result.scalar_one_or_none()
    if not base:
        raise not_found_error("Exercise")
    if not base.is_default:
        raise HTTPException(status_code=400, detail="Only global exercises can be overridden")

    override = ExerciseModel(
        id=f"ex_override_{uuid.uuid4().hex[:10]}",
        name=body.name if body.name is not None else base.name,
        muscle_group_id=body.muscle_group_id if body.muscle_group_id is not None else base.muscle_group_id,
        modality=body.modality if body.modality is not None else base.modality,
        tracking_type=body.tracking_type if body.tracking_type is not None else base.tracking_type,
        image_asset=body.image_asset if body.image_asset is not None else base.image_asset,
        is_default=False,
        user_id=tenant_ctx.membership.user_id if tenant_ctx.membership else None,
        gym_id=tenant_ctx.gym_id,
        source_exercise_id=base.id,
    )
    session.add(override)
    await session.commit()
    await session.refresh(override)

    mg_name = None
    if override.muscle_group_id:
        mg_result = await session.execute(
            select(MuscleGroupModel.name).where(MuscleGroupModel.id == override.muscle_group_id)
        )
        mg_name = mg_result.scalar_one_or_none()

    return ExerciseResponse(
        id=override.id,
        name=override.name,
        muscle_group_id=override.muscle_group_id,
        muscle_group_name=mg_name,
        modality=override.modality,
        tracking_type=override.tracking_type,
        image_asset=override.image_asset,
        is_default=override.is_default,
        origin=_exercise_origin(override),
        source_exercise_id=override.source_exercise_id,
        created_at=override.created_at.isoformat(),
    )


@router.post("/management/uploads/exercise-image", response_model=ExerciseImageUploadResponse)
async def upload_exercise_image(
    image: UploadFile = File(...),
    tenant_ctx: TenantContext = Depends(require_exercises_write),
):
    """Upload exercise image and return public URL."""
    from app.services.storage import storage as _storage

    # SVG entra aqui porque o autor é a academia, sob `exercises:write` — é
    # conteúdo curado, não upload de usuário final.
    image_bytes, tipo_da_imagem = await read_validated_image(
        image,
        allowed_types=IMAGE_TYPES | {"image/svg+xml"},
    )

    suffix = Path(image.filename or "exercise").suffix or ".png"
    object_name = f"exercises/{tenant_ctx.gym_id}/{uuid.uuid4().hex}{suffix}"

    try:
        image_url = _storage.upload_to(object_name, image_bytes, tipo_da_imagem)
    except ERROS_DE_STORAGE as exc:
        raise storage_error("imagem", exc) from exc

    return ExerciseImageUploadResponse(image_url=image_url)


@router.delete("/management/exercises/{exercise_id}")
async def delete_exercise(
    exercise_id: str,
    tenant_ctx: TenantContext = Depends(require_exercises_delete),
    session: AsyncSession = Depends(get_session),
):
    """Delete a non-default exercise."""
    result = await session.execute(select(ExerciseModel).where(ExerciseModel.id == exercise_id))
    ex = result.scalar_one_or_none()
    if not ex:
        raise not_found_error("Exercise")
    if ex.is_default:
        raise HTTPException(status_code=400, detail="Default exercise cannot be deleted")
    if ex.gym_id not in (None, tenant_ctx.gym_id):
        raise HTTPException(status_code=403, detail="Exercise does not belong to current gym")

    nome_apagado = ex.name
    await session.delete(ex)
    await _write_audit_log(
        session,
        actor_user_id=_ator(tenant_ctx),
        gym_id=tenant_ctx.gym_id,
        resource_type="exercise",
        action="delete",
        resource_id=exercise_id,
        payload={"name": nome_apagado},
    )
    await session.commit()
    return {"success": True}


# =============================================================================
# S8: WORKOUT TEMPLATES
# =============================================================================


class TemplateExerciseItem(BaseModel):
    exercise_id: str
    order_index: int = 0
    default_weight: float | None = None
    default_reps: int | None = None
    default_sets: int | None = None


class TemplateCreate(BaseModel):
    name: str
    description: str | None = None
    category: str = "Hipertrofia"
    intensity: str = "Intermediário"
    illustration_image: str | None = None
    exercises: list[TemplateExerciseItem] = []


class TemplateUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    category: str | None = None
    intensity: str | None = None
    illustration_image: str | None = None
    exercises: list[TemplateExerciseItem] | None = None


class TemplateExerciseResponse(BaseModel):
    exercise_id: str
    exercise_name: str
    order_index: int
    default_weight: float | None
    default_reps: int | None
    default_sets: int | None


class TemplateResponse(BaseModel):
    id: str
    name: str
    description: str | None
    category: str
    intensity: str
    illustration_image: str | None = None
    origin: str
    exercises: list[TemplateExerciseResponse]
    exercise_count: int
    created_at: str


class TemplateListResponse(BaseModel):
    items: list[TemplateResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class TemplateImageUploadResponse(BaseModel):
    image_url: str


ALLOWED_TEMPLATE_CATEGORIES = {"Hipertrofia", "Emagrecimento", "Força", "Funcional", "Cardio"}
ALLOWED_TEMPLATE_INTENSITIES = {"Iniciante", "Intermediário", "Avançado"}


def _normalize_template_category(value: str) -> str:
    normalized = (value or "").strip().title()
    if normalized not in ALLOWED_TEMPLATE_CATEGORIES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid category. Allowed: {', '.join(sorted(ALLOWED_TEMPLATE_CATEGORIES))}",
        )
    return normalized


def _normalize_template_intensity(value: str) -> str:
    normalized = (value or "").strip().title()
    if normalized not in ALLOWED_TEMPLATE_INTENSITIES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid intensity. Allowed: {', '.join(sorted(ALLOWED_TEMPLATE_INTENSITIES))}",
        )
    return normalized


async def _build_template_response(
    template: WorkoutTemplateModel,
    session: AsyncSession,
) -> TemplateResponse:
    ex_result = await session.execute(
        select(WorkoutTemplateExerciseModel, ExerciseModel.name)
        .outerjoin(ExerciseModel, WorkoutTemplateExerciseModel.exercise_id == ExerciseModel.id)
        .where(WorkoutTemplateExerciseModel.template_id == template.id)
        .order_by(WorkoutTemplateExerciseModel.order_index)
    )
    ex_rows = ex_result.all()
    ex_items = [
        TemplateExerciseResponse(
            exercise_id=te.exercise_id,
            exercise_name=exercise_name or "Exercício removido",
            order_index=te.order_index,
            default_weight=te.default_weight,
            default_reps=te.default_reps,
            default_sets=te.default_sets,
        )
        for te, exercise_name in ex_rows
    ]
    return TemplateResponse(
        id=template.id,
        name=template.name,
        description=template.description,
        category=template.category,
        intensity=template.intensity,
        illustration_image=template.illustration_image,
        origin="global" if template.user_id is None else "gym",
        exercises=ex_items,
        exercise_count=len(ex_items),
        created_at=template.created_at.isoformat(),
    )


async def _get_gym_user_ids(tenant_ctx: TenantContext, session: AsyncSession) -> list[str]:
    result = await session.execute(
        select(GymMembershipModel.user_id).where(
            and_(
                GymMembershipModel.gym_id == tenant_ctx.gym_id,
                GymMembershipModel.is_active.is_(True),
            )
        )
    )
    return [row[0] for row in result.all()]


@router.get("/management/workout-templates", response_model=TemplateListResponse)
async def list_templates(
    category: str | None = Query(None),
    intensity: str | None = Query(None),
    search: str | None = Query(None),
    origin: str | None = Query(None, pattern="^(all|global|gym)$"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=50),
    tenant_ctx: TenantContext = Depends(require_templates_read),
    session: AsyncSession = Depends(get_session),
):
    """List workout templates."""
    gym_user_ids = await _get_gym_user_ids(tenant_ctx, session)
    query = select(WorkoutTemplateModel).where(
        (WorkoutTemplateModel.user_id.is_(None)) | (WorkoutTemplateModel.user_id.in_(gym_user_ids))
    )
    if origin == "global":
        query = query.where(WorkoutTemplateModel.user_id.is_(None))
    elif origin == "gym":
        query = query.where(WorkoutTemplateModel.user_id.in_(gym_user_ids))

    if category:
        query = query.where(WorkoutTemplateModel.category == _normalize_template_category(category))
    if intensity:
        query = query.where(WorkoutTemplateModel.intensity == _normalize_template_intensity(intensity))
    if search and search.strip():
        like = f"%{search.strip()}%"
        query = query.where((WorkoutTemplateModel.name.ilike(like)) | (WorkoutTemplateModel.description.ilike(like)))

    total_result = await session.execute(select(func.count()).select_from(query.subquery()))
    total = int(total_result.scalar() or 0)
    offset = (page - 1) * page_size
    result = await session.execute(
        query.order_by(WorkoutTemplateModel.created_at.desc()).offset(offset).limit(page_size)
    )
    templates = result.scalars().all()
    items = [await _build_template_response(t, session) for t in templates]
    total_pages = max(1, (total + page_size - 1) // page_size)
    return TemplateListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.post("/management/workout-templates", response_model=TemplateResponse)
async def create_template(
    body: TemplateCreate,
    tenant_ctx: TenantContext = Depends(require_templates_write),
    session: AsyncSession = Depends(get_session),
):
    """Create a workout template with exercises."""
    t = WorkoutTemplateModel(
        id=f"tpl_{uuid.uuid4().hex[:8]}",
        name=body.name,
        description=body.description,
        category=_normalize_template_category(body.category),
        intensity=_normalize_template_intensity(body.intensity),
        illustration_image=body.illustration_image,
        user_id=tenant_ctx.membership.user_id if tenant_ctx.membership else None,
    )
    session.add(t)
    await session.flush()

    for ex in body.exercises:
        te = WorkoutTemplateExerciseModel(
            id=f"tplex_{uuid.uuid4().hex[:8]}",
            template_id=t.id,
            exercise_id=ex.exercise_id,
            order_index=ex.order_index,
            default_weight=ex.default_weight,
            default_reps=ex.default_reps,
            default_sets=ex.default_sets,
        )
        session.add(te)

    await session.commit()
    await session.refresh(t)
    return await _build_template_response(t, session)


@router.get("/management/workout-templates/{template_id}", response_model=TemplateResponse)
async def get_template(
    template_id: str,
    tenant_ctx: TenantContext = Depends(require_templates_read),
    session: AsyncSession = Depends(get_session),
):
    """Get template detail."""
    gym_user_ids = await _get_gym_user_ids(tenant_ctx, session)
    result = await session.execute(select(WorkoutTemplateModel).where(WorkoutTemplateModel.id == template_id))
    template = result.scalar_one_or_none()
    if not template or (template.user_id and template.user_id not in gym_user_ids):
        raise not_found_error("Template")
    return await _build_template_response(template, session)


@router.patch("/management/workout-templates/{template_id}", response_model=TemplateResponse)
async def update_template(
    template_id: str,
    body: TemplateUpdate,
    tenant_ctx: TenantContext = Depends(require_templates_write),
    session: AsyncSession = Depends(get_session),
):
    """Update template and optional exercise items."""
    gym_user_ids = await _get_gym_user_ids(tenant_ctx, session)
    result = await session.execute(select(WorkoutTemplateModel).where(WorkoutTemplateModel.id == template_id))
    template = result.scalar_one_or_none()
    if not template or (template.user_id and template.user_id not in gym_user_ids):
        raise not_found_error("Template")

    if body.name is not None:
        template.name = body.name
    if body.description is not None:
        template.description = body.description
    if body.category is not None:
        template.category = _normalize_template_category(body.category)
    if body.intensity is not None:
        template.intensity = _normalize_template_intensity(body.intensity)
    if body.illustration_image is not None:
        template.illustration_image = body.illustration_image
    template.updated_at = utc_now_naive()

    if body.exercises is not None:
        existing_items = await session.execute(
            select(WorkoutTemplateExerciseModel).where(WorkoutTemplateExerciseModel.template_id == template_id)
        )
        for existing in existing_items.scalars().all():
            await session.delete(existing)
        for ex in body.exercises:
            session.add(
                WorkoutTemplateExerciseModel(
                    id=f"tplex_{uuid.uuid4().hex[:8]}",
                    template_id=template_id,
                    exercise_id=ex.exercise_id,
                    order_index=ex.order_index,
                    default_weight=ex.default_weight,
                    default_reps=ex.default_reps,
                    default_sets=ex.default_sets,
                )
            )

    await session.commit()
    await session.refresh(template)
    return await _build_template_response(template, session)


@router.post(
    "/management/workout-templates/{template_id}/illustration",
    response_model=TemplateImageUploadResponse,
)
async def upload_template_illustration(
    template_id: str,
    image: UploadFile = File(...),
    tenant_ctx: TenantContext = Depends(require_templates_write),
    session: AsyncSession = Depends(get_session),
):
    """Upload and persist template illustration image."""
    from app.services.storage import storage as _storage

    gym_user_ids = await _get_gym_user_ids(tenant_ctx, session)
    result = await session.execute(select(WorkoutTemplateModel).where(WorkoutTemplateModel.id == template_id))
    template = result.scalar_one_or_none()
    if not template or (template.user_id and template.user_id not in gym_user_ids):
        raise not_found_error("Template")

    # Mesma regra do exercise-image: SVG entra porque o autor é a academia,
    # sob `templates:write`.
    image_bytes, tipo_da_imagem = await read_validated_image(
        image,
        allowed_types=IMAGE_TYPES | {"image/svg+xml"},
    )

    suffix = Path(image.filename or "template").suffix or ".png"
    object_name = f"templates/{tenant_ctx.gym_id}/{uuid.uuid4().hex}{suffix}"

    try:
        image_url = _storage.upload_to(object_name, image_bytes, tipo_da_imagem)
    except ERROS_DE_STORAGE as exc:
        raise storage_error("imagem", exc) from exc

    template.illustration_image = image_url
    template.updated_at = utc_now_naive()
    await session.commit()
    return TemplateImageUploadResponse(image_url=image_url)


@router.delete("/management/workout-templates/{template_id}")
async def delete_template(
    template_id: str,
    tenant_ctx: TenantContext = Depends(require_templates_delete),
    session: AsyncSession = Depends(get_session),
):
    """Delete a workout template and its items."""
    gym_user_ids = await _get_gym_user_ids(tenant_ctx, session)
    result = await session.execute(select(WorkoutTemplateModel).where(WorkoutTemplateModel.id == template_id))
    template = result.scalar_one_or_none()
    if not template or (template.user_id and template.user_id not in gym_user_ids):
        raise not_found_error("Template")

    items_result = await session.execute(
        select(WorkoutTemplateExerciseModel).where(WorkoutTemplateExerciseModel.template_id == template_id)
    )
    for item in items_result.scalars().all():
        await session.delete(item)

    nome_apagado = template.name
    await session.delete(template)
    await _write_audit_log(
        session,
        actor_user_id=_ator(tenant_ctx),
        gym_id=tenant_ctx.gym_id,
        resource_type="workout_template",
        action="delete",
        resource_id=template_id,
        payload={"name": nome_apagado},
    )
    await session.commit()
    return {"success": True}


@router.post("/management/workout-templates/{template_id}/publish")
async def publish_template(
    template_id: str,
    tenant_ctx: TenantContext = Depends(require_templates_write),
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Submit template to governed community catalog (pending approval)."""
    gym_user_ids = await _get_gym_user_ids(tenant_ctx, session)
    result = await session.execute(select(WorkoutTemplateModel).where(WorkoutTemplateModel.id == template_id))
    template = result.scalar_one_or_none()
    if not template or (template.user_id and template.user_id not in gym_user_ids):
        raise not_found_error("Template")

    detail = await _build_template_response(template, session)

    existing = await session.execute(
        select(CommunityTemplateModel).where(
            and_(
                CommunityTemplateModel.author_user_id == user.id,
                CommunityTemplateModel.gym_id == tenant_ctx.gym_id,
                CommunityTemplateModel.name == template.name,
            )
        )
    )
    community = existing.scalar_one_or_none()
    payload = json.dumps(detail.model_dump())
    if community:
        community.description = template.description
        community.illustration_image = template.illustration_image
        community.total_exercises = detail.exercise_count
        community.payload_json = payload
        community.approval_status = "pending"
        community.source = "gym"
        community.updated_at = utc_now_naive()
    else:
        community = CommunityTemplateModel(
            id=f"ct_{uuid.uuid4().hex[:10]}",
            author_user_id=user.id,
            gym_id=tenant_ctx.gym_id,
            name=template.name,
            description=template.description,
            illustration_image=template.illustration_image,
            workouts_count=1,
            total_exercises=detail.exercise_count,
            payload_json=payload,
            is_professional=tenant_ctx.role in ("professional", "manager", "owner"),
            approval_status="pending",
            source="gym",
        )
        session.add(community)

    await session.commit()
    return {
        "success": True,
        "community_template_id": community.id,
        "approval_status": "pending",
    }


class CommunityTemplateManagementResponse(BaseModel):
    id: str
    name: str
    description: str | None
    illustration_image: str | None = None
    author_user_id: str
    gym_id: str | None
    workouts_count: int
    total_exercises: int
    approval_status: str
    source: str
    created_at: str
    updated_at: str
    approved_by_user_id: str | None = None
    approved_at: str | None = None


def _community_to_response(template: CommunityTemplateModel) -> CommunityTemplateManagementResponse:
    return CommunityTemplateManagementResponse(
        id=template.id,
        name=template.name,
        description=template.description,
        illustration_image=template.illustration_image,
        author_user_id=template.author_user_id,
        gym_id=template.gym_id,
        workouts_count=template.workouts_count,
        total_exercises=template.total_exercises,
        approval_status=template.approval_status,
        source=template.source,
        created_at=template.created_at.isoformat(),
        updated_at=template.updated_at.isoformat(),
        approved_by_user_id=template.approved_by_user_id,
        approved_at=template.approved_at.isoformat() if template.approved_at else None,
    )


@router.get(
    "/management/community-templates",
    response_model=list[CommunityTemplateManagementResponse],
)
async def list_community_templates_for_management(
    status_filter: str | None = Query(None, alias="status"),
    scope: str = Query("all", pattern="^(all|global|gym)$"),
    tenant_ctx: TenantContext = Depends(require_templates_read),
    session: AsyncSession = Depends(get_session),
):
    """List governed community templates for management and moderation."""
    query = select(CommunityTemplateModel)

    if scope == "global":
        query = query.where(CommunityTemplateModel.gym_id.is_(None))
    elif scope == "gym":
        query = query.where(CommunityTemplateModel.gym_id == tenant_ctx.gym_id)
    else:
        query = query.where(
            (CommunityTemplateModel.gym_id.is_(None)) | (CommunityTemplateModel.gym_id == tenant_ctx.gym_id)
        )

    if status_filter:
        query = query.where(CommunityTemplateModel.approval_status == status_filter)

    query = query.order_by(CommunityTemplateModel.updated_at.desc()).limit(200)
    result = await session.execute(query)
    templates = result.scalars().all()
    return [_community_to_response(t) for t in templates]


@router.post(
    "/management/community-templates/{template_id}/approve",
    response_model=CommunityTemplateManagementResponse,
)
async def approve_community_template(
    template_id: str,
    tenant_ctx: TenantContext = Depends(require_templates_write),
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    if tenant_ctx.role != "owner":
        raise HTTPException(status_code=403, detail="Only owner can approve templates")

    result = await session.execute(select(CommunityTemplateModel).where(CommunityTemplateModel.id == template_id))
    template = result.scalar_one_or_none()
    if not template:
        raise not_found_error("Community template")
    if template.gym_id not in (None, tenant_ctx.gym_id):
        raise HTTPException(status_code=403, detail="Gym mismatch")

    template.approval_status = "approved"
    template.approved_by_user_id = user.id
    template.approved_at = utc_now_naive()
    template.updated_at = utc_now_naive()
    await session.commit()
    await session.refresh(template)
    return _community_to_response(template)


@router.post(
    "/management/community-templates/{template_id}/reject",
    response_model=CommunityTemplateManagementResponse,
)
async def reject_community_template(
    template_id: str,
    tenant_ctx: TenantContext = Depends(require_templates_write),
    user: UserModel = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    if tenant_ctx.role != "owner":
        raise HTTPException(status_code=403, detail="Only owner can reject templates")

    result = await session.execute(select(CommunityTemplateModel).where(CommunityTemplateModel.id == template_id))
    template = result.scalar_one_or_none()
    if not template:
        raise not_found_error("Community template")
    if template.gym_id not in (None, tenant_ctx.gym_id):
        raise HTTPException(status_code=403, detail="Gym mismatch")

    template.approval_status = "rejected"
    template.approved_by_user_id = user.id
    template.approved_at = utc_now_naive()
    template.updated_at = utc_now_naive()
    await session.commit()
    await session.refresh(template)
    return _community_to_response(template)


# =============================================================================
# S9: GAMIFICATION
# =============================================================================


class AchievementResponse(BaseModel):
    id: str
    name: str
    description: str
    xp_reward: int
    category: str
    is_active: bool
    unlock_count: int


class AchievementUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    xp_reward: int | None = None
    category: str | None = None
    is_active: bool | None = None


class AchievementCreate(BaseModel):
    name: str
    description: str
    xp_reward: int = 50
    category: str = "general"


#: Os três que o dashboard oferece no seletor. Fora dessa lista o desafio
#: nasce sem sentido de duração e o filtro da tela não o encontra.
TIPOS_DE_DESAFIO = ("weekly", "monthly", "custom")


class ChallengeResponse(BaseModel):
    id: str
    title: str
    description: str
    type: str
    target: int
    xp_bonus: int
    start_date: str
    end_date: str
    is_active: bool
    participant_count: int


class ChallengeCreate(BaseModel):
    title: str
    description: str
    type: str = "weekly"
    target: int = 5
    xp_bonus: int = 200
    start_date: datetime
    end_date: datetime


class ChallengeUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    type: str | None = None
    target: int | None = None
    xp_bonus: int | None = None
    start_date: datetime | None = None
    end_date: datetime | None = None
    is_active: bool | None = None


class GamificationOverview(BaseModel):
    total_users: int
    avg_level: float
    avg_streak: float
    total_achievements_unlocked: int


class XPRule(BaseModel):
    rule: str
    value: int


class XPRuleUpdate(BaseModel):
    rules: list[XPRule]


class LevelRule(BaseModel):
    level: int
    min_xp: int
    title: str


DEFAULT_XP_RULES: dict[str, int] = {
    "workout_completed": 50,
    "workout_45_min_bonus": 10,
    "workout_60_min_bonus": 25,
    "streak_7_days_bonus": 100,
    "streak_30_days_bonus": 500,
}


@router.get("/management/gamification/overview", response_model=GamificationOverview)
async def get_gamification_overview(
    tenant_ctx: TenantContext = Depends(require_overview_read),
    session: AsyncSession = Depends(get_session),
):
    """Get gamification stats for the gym."""
    # Users in this gym
    user_count_result = await session.execute(
        select(func.count())
        .select_from(GymMembershipModel)
        .where(GymMembershipModel.gym_id == tenant_ctx.gym_id)
        .where(GymMembershipModel.is_active.is_(True))
    )
    total_users = user_count_result.scalar() or 0

    # Average level
    avg_level_result = await session.execute(
        select(func.avg(UserLevelModel.level))
        .join(GymMembershipModel, UserLevelModel.user_id == GymMembershipModel.user_id)
        .where(GymMembershipModel.gym_id == tenant_ctx.gym_id)
    )
    avg_level = round(avg_level_result.scalar() or 1, 1)

    achievements_result = await session.execute(
        select(func.count())
        .select_from(GymAchievementModel)
        .where(GymAchievementModel.gym_id == tenant_ctx.gym_id)
        .where(GymAchievementModel.is_active.is_(True))
    )

    return GamificationOverview(
        total_users=total_users,
        avg_level=avg_level,
        avg_streak=0.0,  # Streaks are per-user, aggregate later
        total_achievements_unlocked=achievements_result.scalar() or 0,
    )


@router.get("/management/gamification/achievements", response_model=list[AchievementResponse])
async def list_achievements(
    tenant_ctx: TenantContext = Depends(require_overview_read),
    session: AsyncSession = Depends(get_session),
):
    """List gym achievements."""
    result = await session.execute(
        select(GymAchievementModel)
        .where(GymAchievementModel.gym_id == tenant_ctx.gym_id)
        .order_by(GymAchievementModel.created_at.desc())
    )
    rows = result.scalars().all()
    return [
        AchievementResponse(
            id=a.id,
            name=a.name,
            description=a.description,
            xp_reward=a.xp_reward,
            category=a.category,
            is_active=a.is_active,
            unlock_count=0,
        )
        for a in rows
    ]


@router.post("/management/gamification/achievements", response_model=AchievementResponse)
async def create_achievement(
    body: AchievementCreate,
    tenant_ctx: TenantContext = Depends(require_members_write),
    session: AsyncSession = Depends(get_session),
):
    """Create achievement in current gym."""
    row = GymAchievementModel(
        id=f"ach_{uuid.uuid4().hex[:10]}",
        gym_id=tenant_ctx.gym_id,
        name=body.name,
        description=body.description,
        xp_reward=body.xp_reward,
        category=body.category,
        is_active=True,
    )
    session.add(row)
    await session.commit()
    await session.refresh(row)

    return AchievementResponse(
        id=row.id,
        name=row.name,
        description=row.description,
        xp_reward=row.xp_reward,
        category=row.category,
        is_active=row.is_active,
        unlock_count=0,
    )


@router.patch("/management/gamification/achievements/{achievement_id}", response_model=AchievementResponse)
async def update_achievement(
    achievement_id: str,
    body: AchievementUpdate,
    tenant_ctx: TenantContext = Depends(require_members_write),
    session: AsyncSession = Depends(get_session),
):
    """Update achievement in current gym."""
    result = await session.execute(
        select(GymAchievementModel).where(
            and_(
                GymAchievementModel.id == achievement_id,
                GymAchievementModel.gym_id == tenant_ctx.gym_id,
            )
        )
    )
    row = result.scalar_one_or_none()
    if not row:
        raise not_found_error("Achievement")

    if body.name is not None:
        row.name = body.name
    if body.description is not None:
        row.description = body.description
    if body.xp_reward is not None:
        row.xp_reward = body.xp_reward
    if body.category is not None:
        row.category = body.category
    if body.is_active is not None:
        row.is_active = body.is_active
    row.updated_at = utc_now_naive()

    await session.commit()
    await session.refresh(row)
    return AchievementResponse(
        id=row.id,
        name=row.name,
        description=row.description,
        xp_reward=row.xp_reward,
        category=row.category,
        is_active=row.is_active,
        unlock_count=0,
    )


@router.get("/management/gamification/xp-rules", response_model=list[XPRule])
async def list_xp_rules(
    tenant_ctx: TenantContext = Depends(require_overview_read),
    session: AsyncSession = Depends(get_session),
):
    """List gym XP rules with defaults fallback."""
    result = await session.execute(select(GymXPRuleModel).where(GymXPRuleModel.gym_id == tenant_ctx.gym_id))
    rows = result.scalars().all()
    values = dict(DEFAULT_XP_RULES)
    for row in rows:
        values[row.rule_key] = row.value
    return [XPRule(rule=k, value=v) for k, v in values.items()]


@router.patch("/management/gamification/xp-rules", response_model=list[XPRule])
async def update_xp_rules(
    body: XPRuleUpdate,
    tenant_ctx: TenantContext = Depends(require_members_write),
    session: AsyncSession = Depends(get_session),
):
    """Upsert gym XP rules."""
    existing_result = await session.execute(select(GymXPRuleModel).where(GymXPRuleModel.gym_id == tenant_ctx.gym_id))
    existing_rows = {row.rule_key: row for row in existing_result.scalars().all()}

    # As regras existentes são lidas antes do laço, então uma chave nova
    # repetida no mesmo corpo não encontraria a primeira inserção — que ainda
    # está pendente na sessão — e criaria uma segunda linha para a mesma chave.
    # `list_xp_rules` monta um dict e esconde isso na resposta, mas as linhas
    # ficam no banco e qual valor vence passa a depender da ordem de leitura.
    # Vale o último valor enviado, que é o que um formulário quer dizer.
    deduped = {rule.rule: rule.value for rule in body.rules}

    for rule_key, rule_value in deduped.items():
        existing = existing_rows.get(rule_key)
        if existing:
            existing.value = rule_value
            existing.updated_at = utc_now_naive()
        else:
            session.add(
                GymXPRuleModel(
                    id=f"xpr_{uuid.uuid4().hex[:10]}",
                    gym_id=tenant_ctx.gym_id,
                    rule_key=rule_key,
                    value=rule_value,
                )
            )

    await session.commit()
    return await list_xp_rules(tenant_ctx, session)


@router.get("/management/gamification/levels", response_model=list[LevelRule])
async def list_gamification_levels(
    tenant_ctx: TenantContext = Depends(require_overview_read),
    session: AsyncSession = Depends(get_session),
):
    """Return level thresholds used by the app."""
    return [
        LevelRule(level=1, min_xp=0, title="Iniciante"),
        LevelRule(level=5, min_xp=500, title="Consistente"),
        LevelRule(level=10, min_xp=1500, title="Intermediário"),
        LevelRule(level=20, min_xp=4000, title="Avançado"),
        LevelRule(level=30, min_xp=8000, title="Elite"),
    ]


# ── Desafios ────────────────────────────────────────────────
#
# O `API_PLAN.md` §7.4 especifica desafios em três linhas, sem schema. Estas
# três rotas existem porque a tela de gamificação do dashboard já as chamava —
# e recebia 404. O contrato das colunas vem de lá.


def _validar_periodo(inicio: datetime, fim: datetime) -> None:
    """Período invertido cria desafio que ninguém consegue completar."""
    if fim <= inicio:
        raise validation_error("'end_date' precisa ser depois de 'start_date'.")


def _validar_tipo(tipo: str) -> None:
    if tipo not in TIPOS_DE_DESAFIO:
        raise validation_error(f"Tipo inválido: {tipo}. Use um de: {', '.join(TIPOS_DE_DESAFIO)}.")


def _validar_meta(target: int, xp_bonus: int) -> None:
    """Meta zero fecha sozinha; meta negativa não fecha nunca."""
    if target < 1:
        raise validation_error("'target' precisa ser pelo menos 1.")
    if xp_bonus < 0:
        raise validation_error("'xp_bonus' não pode ser negativo.")


async def _contagem_de_participantes(session: AsyncSession, ids: list[str]) -> dict[str, int]:
    """Uma consulta para todos, não uma por desafio."""
    if not ids:
        return {}
    resultado = await session.execute(
        select(ChallengeParticipantModel.challenge_id, func.count())
        .where(ChallengeParticipantModel.challenge_id.in_(ids))
        .group_by(ChallengeParticipantModel.challenge_id)
    )
    return {challenge_id: total for challenge_id, total in resultado.all()}


def _resposta_de_desafio(row: GymChallengeModel, participantes: int) -> ChallengeResponse:
    return ChallengeResponse(
        id=row.id,
        title=row.title,
        description=row.description,
        type=row.type,
        target=row.target,
        xp_bonus=row.xp_bonus,
        start_date=row.start_date.isoformat(),
        end_date=row.end_date.isoformat(),
        is_active=row.is_active,
        participant_count=participantes,
    )


@router.get("/management/gamification/challenges", response_model=list[ChallengeResponse])
async def list_challenges(
    tenant_ctx: TenantContext = Depends(require_overview_read),
    session: AsyncSession = Depends(get_session),
):
    """Desafios da academia atual, do mais recente para o mais antigo."""
    resultado = await session.execute(
        select(GymChallengeModel)
        .where(GymChallengeModel.gym_id == tenant_ctx.gym_id)
        .order_by(GymChallengeModel.created_at.desc())
    )
    linhas = list(resultado.scalars().all())
    contagem = await _contagem_de_participantes(session, [linha.id for linha in linhas])
    return [_resposta_de_desafio(linha, contagem.get(linha.id, 0)) for linha in linhas]


@router.post("/management/gamification/challenges", response_model=ChallengeResponse)
async def create_challenge(
    body: ChallengeCreate,
    tenant_ctx: TenantContext = Depends(require_members_write),
    session: AsyncSession = Depends(get_session),
):
    """Cria desafio na academia atual."""
    _validar_tipo(body.type)
    _validar_meta(body.target, body.xp_bonus)
    _validar_periodo(body.start_date, body.end_date)

    linha = GymChallengeModel(
        id=f"chl_{uuid.uuid4().hex[:10]}",
        gym_id=tenant_ctx.gym_id,
        title=body.title,
        description=body.description,
        type=body.type,
        target=body.target,
        xp_bonus=body.xp_bonus,
        start_date=body.start_date,
        end_date=body.end_date,
        is_active=True,
    )
    session.add(linha)
    await session.commit()
    await session.refresh(linha)
    return _resposta_de_desafio(linha, 0)


@router.patch("/management/gamification/challenges/{challenge_id}", response_model=ChallengeResponse)
async def update_challenge(
    challenge_id: str,
    body: ChallengeUpdate,
    tenant_ctx: TenantContext = Depends(require_members_write),
    session: AsyncSession = Depends(get_session),
):
    """Atualiza desafio da academia atual."""
    resultado = await session.execute(
        select(GymChallengeModel).where(
            and_(
                GymChallengeModel.id == challenge_id,
                GymChallengeModel.gym_id == tenant_ctx.gym_id,
            )
        )
    )
    linha = resultado.scalar_one_or_none()
    if not linha:
        raise not_found_error("Challenge")

    if body.type is not None:
        _validar_tipo(body.type)
        linha.type = body.type
    if body.title is not None:
        linha.title = body.title
    if body.description is not None:
        linha.description = body.description
    if body.target is not None or body.xp_bonus is not None:
        _validar_meta(
            body.target if body.target is not None else linha.target,
            body.xp_bonus if body.xp_bonus is not None else linha.xp_bonus,
        )
    if body.target is not None:
        linha.target = body.target
    if body.xp_bonus is not None:
        linha.xp_bonus = body.xp_bonus
    if body.start_date is not None:
        linha.start_date = body.start_date
    if body.end_date is not None:
        linha.end_date = body.end_date
    # Validado depois de aplicar: mudar só uma das pontas pode inverter o
    # período contra a outra, que continua como estava.
    _validar_periodo(linha.start_date, linha.end_date)
    if body.is_active is not None:
        linha.is_active = body.is_active
    linha.updated_at = utc_now_naive()

    await session.commit()
    await session.refresh(linha)
    contagem = await _contagem_de_participantes(session, [linha.id])
    return _resposta_de_desafio(linha, contagem.get(linha.id, 0))


# =============================================================================
# S10: WHITE-LABEL + REFERRALS + PREMIUM
# =============================================================================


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

    primary_color = normalize_hex_color(
        body.primary_color_hex,
        field_name="primary_color_hex",
    )
    secondary_color = normalize_hex_color(
        body.secondary_color_hex,
        field_name="secondary_color_hex",
    )
    logo_url = normalize_http_url(body.logo_url, field_name="logo_url")
    support_url = normalize_http_url(body.support_url, field_name="support_url")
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
        branding.updated_at = utc_now_naive()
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

    await _write_audit_log(
        session,
        actor_user_id=_ator(tenant_ctx),
        gym_id=tenant_ctx.gym_id,
        resource_type="gym_branding",
        action="update",
        resource_id=branding.id,
        payload=body.model_dump(exclude_none=True),
    )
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

    # Validação comum: esta rota não tinha o fallback por extensão que
    # `branding` já usava, e recusava imagem legítima enviada como
    # `application/octet-stream`.
    file_bytes, tipo_do_logo = await read_validated_image(logo)

    # Upload ao MinIO com prefixo de logos
    object_name = f"logos/{tenant_ctx.gym_id}/{uuid.uuid4().hex}{Path(logo.filename or 'logo').suffix or '.jpg'}"
    try:
        logo_url = _storage.upload_to(object_name, file_bytes, tipo_do_logo)
    except ERROS_DE_STORAGE as exc:
        raise storage_error("logo", exc) from exc

    # Persiste no banco
    result = await session.execute(select(GymBrandingModel).where(GymBrandingModel.gym_slug == tenant_ctx.gym.slug))
    branding = result.scalar_one_or_none()

    if branding:
        branding.logo_url = logo_url
        branding.updated_at = utc_now_naive()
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
    from app.models.referral import ReferralClaimModel, ReferralCodeModel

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
        .join(ReferralCodeModel, ReferralClaimModel.referral_code_id == ReferralCodeModel.id)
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
        .where(UserModel.is_premium.is_(True))
    )
    total_premium = premium_result.scalar() or 0

    return {"total_premium": total_premium, "expired": 0, "active": total_premium}


# =============================================================================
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
    # A matriz RBAC é catálogo de plataforma, não recurso da academia: quem edita
    # muda o comportamento de todas. O papel de dono dá `*:*` dentro do tenant e
    # mesmo assim não alcança a matriz. Sem este campo o dashboard mostrava
    # "Salvar" para todo dono e o PUT respondia 403 sempre.
    is_superuser: bool = False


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
    user: UserModel = Depends(get_current_user),
):
    """Return effective role and permissions for current tenant context."""
    superusuario = bool(getattr(user, "is_superuser", False))
    if tenant_ctx.role == "owner":
        # Owner has implicit full access on backend.
        return PermissionMeResponse(role=tenant_ctx.role, permissions=["*:*"], is_superuser=superusuario)
    return PermissionMeResponse(
        role=tenant_ctx.role,
        permissions=sorted(set(tenant_ctx.permissions)),
        is_superuser=superusuario,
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
    _superusuario: UserModel = Depends(require_superuser),
    session: AsyncSession = Depends(get_session),
):
    """Batch update the platform-wide permission matrix.

    Esta rota apaga as linhas dos papéis tocados antes de recriar. Sendo a
    tabela de plataforma, um dono de academia conseguia esvaziar o papel
    `manager` para **todas** as academias de uma vez.
    """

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

    await _write_audit_log(
        session,
        actor_user_id=_ator(tenant_ctx),
        gym_id=tenant_ctx.gym_id,
        resource_type="permission_matrix",
        action="update",
        payload={
            "roles": sorted(touched_roles),
            "granted": sorted(f"{r}:{res}:{a}" for r, res, a in to_add),
            "revoked": sorted(f"{row.role}:{row.resource}:{row.action}" for row in to_delete),
        },
    )
    await session.commit()
    return await get_permissions_matrix(tenant_ctx=tenant_ctx, session=session)


@router.post("/management/permissions", response_model=PermissionResponse)
async def create_permission(
    body: PermissionCreate,
    tenant_ctx: TenantContext = Depends(require_permissions_write),
    _superusuario: UserModel = Depends(require_superuser),
    session: AsyncSession = Depends(get_session),
):
    """Create a new permission in the platform-wide catalog."""
    if body.role not in VALID_ROLES:
        raise validation_error(f"Papel inválido: {body.role}. Use um de: {', '.join(sorted(VALID_ROLES))}.")
    p = PermissionModel(
        id=f"perm_{uuid.uuid4().hex[:8]}",
        role=body.role,
        resource=body.resource,
        action=body.action,
    )
    session.add(p)
    await _write_audit_log(
        session,
        actor_user_id=_ator(tenant_ctx),
        gym_id=tenant_ctx.gym_id,
        resource_type="permission",
        action="create",
        resource_id=p.id,
        payload={"role": p.role, "resource": p.resource, "action": p.action},
    )
    await session.commit()
    await session.refresh(p)
    return PermissionResponse(id=p.id, role=p.role, resource=p.resource, action=p.action)


@router.delete("/management/permissions/{permission_id}")
async def delete_permission(
    permission_id: str,
    tenant_ctx: TenantContext = Depends(require_permissions_delete),
    _superusuario: UserModel = Depends(require_superuser),
    session: AsyncSession = Depends(get_session),
):
    """Delete a permission from the platform-wide catalog."""
    result = await session.execute(select(PermissionModel).where(PermissionModel.id == permission_id))
    p = result.scalar_one_or_none()
    if not p:
        raise not_found_error("Permission")
    revogada = {"role": p.role, "resource": p.resource, "action": p.action}
    await session.delete(p)
    await _write_audit_log(
        session,
        actor_user_id=_ator(tenant_ctx),
        gym_id=tenant_ctx.gym_id,
        resource_type="permission",
        action="delete",
        resource_id=permission_id,
        payload=revogada,
    )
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
        row.updated_at = utc_now_naive()
    else:
        row = GymSettingsModel(
            id=f"gset_{uuid.uuid4().hex[:10]}",
            gym_id=tenant_ctx.gym_id,
            unit_system=body.unit_system,
            language=body.language,
            notifications_enabled=body.notifications_enabled,
        )
        session.add(row)

    await _write_audit_log(
        session,
        actor_user_id=_ator(tenant_ctx),
        gym_id=tenant_ctx.gym_id,
        resource_type="gym_settings",
        action="update",
        resource_id=row.id,
        payload=body.model_dump(),
    )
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
    now = utc_now_naive()

    # Active members
    active_result = await session.execute(
        select(func.count())
        .select_from(GymMembershipModel)
        .where(GymMembershipModel.gym_id == tenant_ctx.gym_id)
        .where(GymMembershipModel.is_active.is_(True))
    )
    active_members = active_result.scalar() or 0

    # Workouts this week
    week_start = _period_start("weekly", now)
    workouts_result = await session.execute(
        select(func.count(WorkoutSessionModel.id))
        .join(UserModel, WorkoutSessionModel.user_id == UserModel.id)
        .join(GymMembershipModel, UserModel.id == GymMembershipModel.user_id)
        .where(GymMembershipModel.gym_id == tenant_ctx.gym_id)
        .where(WorkoutSessionModel.started_at >= week_start)
    )
    workouts_week = workouts_result.scalar() or 0

    # Receita do mês corrente: soma das faturas efetivamente pagas por quem é
    # membro desta academia. Era `0.0` fixo, com um comentário dizendo que
    # faltava acompanhar assinatura — e o dashboard exibia esse zero como se
    # fosse a receita real da academia.
    #
    # O vínculo é pela associação, não por uma coluna na fatura: `invoices`
    # tem `gym_id`, mas nem o checkout nem a contratação de consultoria o
    # preenchem, então somar por ele daria zero de novo. Só entra `paid`: o
    # que está `pending` é cobrança emitida, não dinheiro recebido.
    inicio_do_mes = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    receita_result = await session.execute(
        select(func.coalesce(func.sum(InvoiceModel.amount_cents), 0))
        .select_from(InvoiceModel)
        .join(GymMembershipModel, InvoiceModel.user_id == GymMembershipModel.user_id)
        .where(GymMembershipModel.gym_id == tenant_ctx.gym_id)
        .where(InvoiceModel.status == "paid")
        .where(InvoiceModel.paid_at >= inicio_do_mes)
    )
    revenue = round((receita_result.scalar() or 0) / 100, 2)

    return {
        "active_members": active_members,
        "workouts_this_week": workouts_week,
        "estimated_revenue": revenue,
        # Continuam zerados, e agora está dito por quê: `churn_rate` depende de
        # uma definição de evasão que o produto ainda não fixou (quantos dias
        # sem treinar contam?), e `nps_score` depende de uma pesquisa que não
        # existe. Calcular qualquer coisa aqui seria inventar número para a
        # academia decidir em cima.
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
    now = utc_now_naive()
    cutoff = _period_start(period, now)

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
        .where(GymMembershipModel.is_active.is_(True))
        .where(SocialPreferenceModel.ranking_opt_in.is_(True))
        .group_by(UserModel.id, UserModel.name)
        .subquery()
    )

    score_column = _leaderboard_score(subquery.c.total_volume)
    result = await session.execute(
        select(
            subquery.c.user_id,
            subquery.c.user_name,
            score_column,
            subquery.c.total_volume.label("volume_kg"),
            subquery.c.session_count,
        )
        .order_by(score_column.desc())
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
    now = utc_now_naive()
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
        normalized_status = normalize_consultation_status(consultation.status)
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
            ProfessionalProfileModel.is_active.is_(True),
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
