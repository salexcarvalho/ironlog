"""IronLog API — Auth dependency (get current user)."""

from datetime import UTC, datetime

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.csrf import enforce_csrf
from app.core.database import get_session
from app.core.errors import premium_required_error
from app.models.user import UserModel
from app.services.auth_service import decode_token

security = HTTPBearer(auto_error=False)


def _extract_access_token(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None,
) -> tuple[str | None, bool]:
    """Resolve token from Authorization Bearer first, then auth cookie."""
    if credentials and credentials.credentials:
        return credentials.credentials, False

    if settings.auth_cookie_enabled:
        cookie_token = request.cookies.get(settings.auth_cookie_access_name)
        if cookie_token:
            return cookie_token, True

    return None, False


async def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
    session: AsyncSession = Depends(get_session),
) -> UserModel:
    """Extract and validate JWT token, return current user."""
    token, using_cookie_auth = _extract_access_token(request, credentials)
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    payload = decode_token(token)

    if payload is None or payload.get("type") != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
        )

    result = await session.execute(select(UserModel).where(UserModel.id == user_id))
    user = result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )

    enforce_csrf(request, using_cookie_auth=using_cookie_auth)

    return user


async def require_premium(
    user: UserModel = Depends(get_current_user),
) -> UserModel:
    """Ensure current user has an active premium subscription."""
    if not user.is_premium:
        raise premium_required_error()

    # If expiration exists and is in the past, treat as non-premium.
    now_utc = datetime.now(UTC).replace(tzinfo=None)
    if user.premium_expires_at and user.premium_expires_at < now_utc:
        raise premium_required_error("Premium subscription has expired")

    return user


async def require_superuser(user: UserModel = Depends(get_current_user)) -> UserModel:
    """Exige superusuário da plataforma, não dono de academia.

    Serve para o que é catálogo de plataforma e não de tenant. O caso que
    motivou: `permissions` (SPECS.md §4.3) não tem `gym_id` de propósito — o
    mapa papel → capacidade é o mesmo em toda academia, e a dimensão de tenant
    vem de `gym_memberships.role` (§4.4). As rotas de escrita, porém, exigiam
    apenas ser dono da academia ativa, e criar academia é aberto a qualquer
    usuário autenticado. Ou seja: qualquer um se registrava, criava a própria
    academia e reescrevia a matriz RBAC de todas as outras.
    """
    if not getattr(user, "is_superuser", False):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only a platform superuser can change the permission matrix",
        )
    return user
