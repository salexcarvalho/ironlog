"""IronLog API — Privacy / audit models (LGPD compliance)."""

from datetime import datetime
from typing import Optional

from sqlmodel import SQLModel, Field

from app.core.datetime_utils import utc_now_naive


class PrivacyRequestModel(SQLModel, table=True):
    """LGPD privacy request from a data subject."""

    __tablename__ = "privacy_requests"

    id: str = Field(primary_key=True)
    user_id: str = Field(..., foreign_key="users.id", index=True)
    gym_id: str | None = Field(None, foreign_key="gyms.id", index=True)
    request_type: str = Field(..., max_length=30, index=True)
    # "access" | "correction" | "deletion" | "portability" | "anonymization"
    status: str = Field(default="pending", max_length=20, index=True)
    # "pending" | "processing" | "completed" | "rejected"
    details: str | None = None
    # Free-text details from the data subject
    data_payload: str | None = None
    # JSON export for access/portability
    sla_due_at: datetime = Field(...)
    # SLA deadline (15 days for standard requests)
    processed_by: str | None = None
    # user_id of processor
    processed_at: datetime | None = None
    rejection_reason: str | None = None
    created_at: datetime = Field(default_factory=utc_now_naive)
    updated_at: datetime = Field(default_factory=utc_now_naive)


class AuditLogModel(SQLModel, table=True):
    """Immutable audit trail for critical operations."""

    __tablename__ = "audit_logs"

    id: str = Field(primary_key=True)
    actor_user_id: str | None = Field(None, foreign_key="users.id", index=True)
    # null for system-initiated actions
    gym_id: str | None = Field(None, foreign_key="gyms.id", index=True)
    resource_type: str = Field(..., max_length=50, index=True)
    # "privacy_request" | "member" | "report" | "slot" | "auth" | etc.
    action: str = Field(..., max_length=50, index=True)
    # "create" | "update" | "delete" | "resolve" | "process" | etc.
    resource_id: str | None = Field(None, max_length=200)
    payload: str | None = None
    # JSON with before/after data
    ip_address: str | None = Field(None, max_length=45)
    user_agent: str | None = Field(None, max_length=500)
    created_at: datetime = Field(default_factory=utc_now_naive)
