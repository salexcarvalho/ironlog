"""Management router — privacy."""

import json
import uuid
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session
from app.core.dependencies import get_current_user
from app.core.errors import not_found_error
from app.core.tenant import (
    TenantContext,
    require_privacy_read,
    require_privacy_write,
)
from app.models.gym import GymMembershipModel
from app.models.privacy import AuditLogModel, PrivacyRequestModel
from app.models.user import UserModel
from app.models.workout import (
    WorkoutSessionModel,
)

router = APIRouter()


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
            "generated_at": datetime.utcnow().isoformat(),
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
        "generated_at": datetime.utcnow().isoformat(),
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

    sla_due = datetime.utcnow() + timedelta(days=SLA_DAYS_STANDARD)

    gym_id = http_request.headers.get("X-Gym-Id")
    if gym_id:
        membership_result = await session.execute(
            select(GymMembershipModel).where(
                GymMembershipModel.user_id == user.id,
                GymMembershipModel.gym_id == gym_id,
                GymMembershipModel.is_active == True,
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

    now = datetime.utcnow()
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
    pr.processed_at = datetime.utcnow()
    pr.updated_at = datetime.utcnow()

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
        pr.updated_at = datetime.utcnow()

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
        generated_at=datetime.utcnow().isoformat(),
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
