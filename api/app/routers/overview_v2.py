"""Overview v2 router skeleton — funnel, period comparison, saved filters.

Scaffolded per ``docs/platform-v2/01-overview-v2.md``. Endpoints are mounted
so that the typegen pipeline (#5) and dashboard wiring can land
incrementally; the analytics endpoints intentionally return HTTP 501 until
the snapshot infrastructure (#2) and the Alembic migration for
``saved_filters`` ship in a follow-up PR.
"""

from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field

from app.core.dependencies import get_current_user
from app.models.user import UserModel

router = APIRouter()


# ── Schemas ─────────────────────────────────────────────────────────────────


class FunnelStage(BaseModel):
    id: str = Field(..., min_length=1, max_length=64)
    label: str = Field(..., min_length=1, max_length=120)
    # Free-form predicate descriptor, evaluated server-side. Validated more
    # strictly when the analytics endpoints are implemented.
    predicate: dict = Field(default_factory=dict)


class FilterPayload(BaseModel):
    """User-defined filter preset for Overview v2.

    Validated shape of the ``saved_filters.payload`` JSON column.
    """

    date_range_preset: str | None = Field(
        default=None,
        description="One of: 'last_7_days' | 'last_30_days' | 'last_90_days' | 'custom'",
        max_length=32,
    )
    segments: list[str] = Field(default_factory=list, max_length=32)
    exclusions: list[str] = Field(default_factory=list, max_length=32)
    funnel_stages: list[FunnelStage] = Field(default_factory=list, max_length=16)


class SavedFilterRead(BaseModel):
    id: str
    name: str
    payload: FilterPayload
    is_default: bool


class SavedFilterCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    payload: FilterPayload
    is_default: bool = False


class SavedFilterUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    payload: FilterPayload | None = None
    is_default: bool | None = None


# ── Analytics endpoints (stubs) ─────────────────────────────────────────────

_NOT_IMPLEMENTED_DETAIL = (
    "Overview v2 analytics endpoints are scaffolded but not yet implemented. "
    "Tracking issue: docs/platform-v2/01-overview-v2.md (PR 1.x). "
    "Depends on #2 (snapshot tables) and the saved_filters Alembic migration."
)


@router.get("/metrics", summary="Overview v2 — metrics with period comparison")
async def get_metrics(
    date_from: date = Query(..., alias="from"),
    date_to: date = Query(..., alias="to"),
    compare_from: date | None = Query(default=None),
    compare_to: date | None = Query(default=None),
    filter_id: str | None = Query(default=None),
    current_user: UserModel = Depends(get_current_user),
):
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail=_NOT_IMPLEMENTED_DETAIL)


@router.get("/funnel", summary="Overview v2 — acquisition/engagement funnel")
async def get_funnel(
    date_from: date = Query(..., alias="from"),
    date_to: date = Query(..., alias="to"),
    filter_id: str | None = Query(default=None),
    current_user: UserModel = Depends(get_current_user),
):
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail=_NOT_IMPLEMENTED_DETAIL)


# ── Saved filters CRUD (stubs) ──────────────────────────────────────────────


@router.get("/saved-filters", response_model=list[SavedFilterRead])
async def list_saved_filters(current_user: UserModel = Depends(get_current_user)):
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail=_NOT_IMPLEMENTED_DETAIL)


@router.post("/saved-filters", response_model=SavedFilterRead, status_code=status.HTTP_201_CREATED)
async def create_saved_filter(
    payload: SavedFilterCreate,
    current_user: UserModel = Depends(get_current_user),
):
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail=_NOT_IMPLEMENTED_DETAIL)


@router.patch("/saved-filters/{filter_id}", response_model=SavedFilterRead)
async def update_saved_filter(
    filter_id: str,
    payload: SavedFilterUpdate,
    current_user: UserModel = Depends(get_current_user),
):
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail=_NOT_IMPLEMENTED_DETAIL)


@router.delete("/saved-filters/{filter_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_saved_filter(
    filter_id: str,
    current_user: UserModel = Depends(get_current_user),
):
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail=_NOT_IMPLEMENTED_DETAIL)
