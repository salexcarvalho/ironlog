"""Health check endpoint with real DB connectivity check."""

from fastapi import APIRouter
from pydantic import BaseModel
from datetime import datetime, timezone

from app.core.database import engine
from app.core.observability import api_observability

router = APIRouter()


class HealthResponse(BaseModel):
    status: str
    timestamp: str
    version: str
    database: str
    redis: str = "pending"


class MetricsResponse(BaseModel):
    timestamp: str
    metrics: dict


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint with real database connectivity check."""
    db_status = "pending"
    try:
        async with engine.connect() as conn:
            await conn.execute(__import__("sqlalchemy").text("SELECT 1"))
            db_status = "connected"
    except Exception:
        db_status = "disconnected"

    return HealthResponse(
        status="ok" if db_status == "connected" else "degraded",
        timestamp=datetime.now(timezone.utc).isoformat(),
        version="0.1.0",
        database=db_status,
    )


@router.get("/health/metrics", response_model=MetricsResponse)
async def health_metrics():
    """Operational metrics snapshot for alerts/dashboards."""
    return MetricsResponse(
        timestamp=datetime.now(timezone.utc).isoformat(),
        metrics=api_observability.snapshot(),
    )
