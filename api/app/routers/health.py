"""Health check endpoint with real DB connectivity check."""

from datetime import UTC, datetime

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.core.database import engine
from app.core.dependencies import require_superuser
from app.core.observability import api_observability
from app.models.user import UserModel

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
        timestamp=datetime.now(UTC).isoformat(),
        version="0.1.0",
        database=db_status,
    )


@router.get("/health/metrics", response_model=MetricsResponse)
async def health_metrics(_superusuario: UserModel = Depends(require_superuser)):
    """Operational metrics snapshot for alerts/dashboards.

    Exige superusuário. O endpoint era público e devolve volume de tráfego,
    latência, contagem de 401/403/5xx e as rotas mais chamadas — reconhecimento
    pronto para quem estivesse sondando a API.
    """
    return MetricsResponse(
        timestamp=datetime.now(UTC).isoformat(),
        metrics=api_observability.snapshot(),
    )
