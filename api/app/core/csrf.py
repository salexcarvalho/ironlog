"""IronLog API — CSRF helpers for cookie-based auth flows."""

import secrets

from fastapi import HTTPException, Request, status

from app.core.config import settings
from app.core.errors import APIError, create_error_response

SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


def generate_csrf_token() -> str:
    """Generate a random CSRF token."""
    return secrets.token_urlsafe(32)


def clear_csrf_cookie_headers() -> dict[str, str | bool | None]:
    """Build common kwargs used to clear CSRF cookie."""
    return {
        "path": "/",
        "domain": settings.auth_cookie_domain,
    }


def csrf_cookie_headers() -> dict[str, str | bool | None]:
    """Build common kwargs for CSRF cookie."""
    return {
        "httponly": False,
        "secure": settings.auth_cookie_secure or settings.auth_cookie_samesite == "none",
        "samesite": settings.auth_cookie_samesite,
        "path": "/",
        "domain": settings.auth_cookie_domain,
    }


def should_enforce_csrf(request: Request, *, using_cookie_auth: bool) -> bool:
    """Return True when this request must pass CSRF validation."""
    if not settings.auth_cookie_enabled or not settings.auth_cookie_csrf_enabled:
        return False
    if not using_cookie_auth:
        return False
    return request.method.upper() not in SAFE_METHODS


def enforce_csrf(request: Request, *, using_cookie_auth: bool) -> None:
    """Validate CSRF token for cookie-authenticated unsafe requests."""
    if not should_enforce_csrf(request, using_cookie_auth=using_cookie_auth):
        return

    expected = request.cookies.get(settings.auth_cookie_csrf_name)
    provided = request.headers.get(settings.auth_cookie_csrf_header)

    if not expected or not provided or expected != provided:
        request.state.csrf_failed = True
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=create_error_response(
                code=APIError.INVALID_REQUEST,
                message="Invalid or missing CSRF token",
                status_code=status.HTTP_403_FORBIDDEN,
            ),
        )
