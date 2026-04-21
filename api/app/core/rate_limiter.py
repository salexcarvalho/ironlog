"""IronLog API — Rate Limiting configuration.

Applies rate limiting to critical endpoints.
"""

import hashlib

from slowapi import Limiter
from slowapi.util import get_remote_address
from starlette.requests import Request

from app.core.config import settings


def _rate_limit_key(request: Request) -> str:
    """Prefer bearer token identity, fallback to client IP."""
    auth_header = request.headers.get("authorization", "")
    if auth_header.startswith("Bearer "):
        token = auth_header.removeprefix("Bearer ").strip()
        if token:
            digest = hashlib.sha256(token.encode("utf-8")).hexdigest()[:32]
            return f"token:{digest}"

    forwarded_for = request.headers.get("x-forwarded-for", "")
    if forwarded_for:
        forwarded_ip = forwarded_for.split(",")[0].strip()
        if forwarded_ip:
            return f"ip:{forwarded_ip}"

    return f"ip:{get_remote_address(request) or 'unknown'}"


# Global limiter instance
limiter = Limiter(
    key_func=_rate_limit_key,
    default_limits=(
        [f"{settings.rate_limit_per_minute}/minute"]
        if settings.rate_limit_per_minute > 0
        else []
    ),
    headers_enabled=True,
)

# ── Endpoint-specific limits ──

# Auth endpoints: stricter limits
AUTH_LIMIT = settings.auth_rate_limit

# Sync endpoints: moderate limits
SYNC_LIMIT = settings.sync_rate_limit

# General API endpoints: standard limits
DEFAULT_LIMIT = "60/minute"

# Admin endpoints: strict limits
ADMIN_LIMIT = settings.admin_rate_limit

# ── Decorator helpers ──

auth_rate_limit = limiter.limit(AUTH_LIMIT)
sync_rate_limit = limiter.limit(SYNC_LIMIT)
default_rate_limit = limiter.limit(DEFAULT_LIMIT)
admin_rate_limit = limiter.limit(ADMIN_LIMIT)
