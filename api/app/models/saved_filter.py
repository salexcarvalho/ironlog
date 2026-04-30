"""Saved-filter model for Overview v2.

Skeleton from PR 1.x of ``docs/platform-v2/01-overview-v2.md``. The actual
table creation lives in an Alembic migration that lands together with the
real ``/overview/v2/*`` endpoints in a follow-up PR. This module is
imported only by ``app.routers.overview_v2`` for type hints today.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, Column
from sqlmodel import Field, SQLModel

from app.core.datetime_utils import utc_now_naive


class SavedFilterModel(SQLModel, table=True):
    __tablename__ = "saved_filters"

    id: str = Field(primary_key=True)
    user_id: str = Field(index=True)
    tenant_id: str = Field(index=True)
    name: str
    payload: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    is_default: bool = Field(default=False)
    created_at: datetime = Field(default_factory=utc_now_naive)
    updated_at: datetime = Field(default_factory=utc_now_naive)
