"""IronLog API — Authentication router."""

import hashlib
import uuid
from datetime import UTC, datetime

import httpx
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, Response, status
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import is_local_env, settings
from app.core.csrf import (
    clear_csrf_cookie_headers,
    csrf_cookie_headers,
    enforce_csrf,
    generate_csrf_token,
)
from app.core.database import get_session
from app.core.datetime_utils import utc_now_naive
from app.core.dependencies import get_current_user
from app.core.logger import logger
from app.core.rate_limiter import auth_rate_limit
from app.models.auth import (
    AuthResponse,
    ForgotPasswordRequest,
    LoginRequest,
    MessageResponse,
    RefreshRequest,
    RegisterRequest,
    ResetPasswordRequest,
    SocialLoginRequest,
    TokenResponse,
    TokensResponse,
    UserResponse,
)
from app.models.password_reset import PasswordResetToken
from app.models.user import UserModel
from app.services.auth_service import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.services.email import enviar_redefinicao_de_senha

router = APIRouter()


# ── Helpers ──


def _user_to_response(user: UserModel) -> UserResponse:
    return UserResponse(
        id=user.id,
        name=user.name,
        email=user.email,
        avatar_url=user.avatar_url,
        weekly_goal=user.weekly_goal,
        unit_system=user.unit_system,
        is_premium=user.is_premium,
        yearly_goal=user.yearly_goal,
        body_weight_kg=user.body_weight_kg,
        created_at=user.created_at.isoformat(),
    )


def _cookie_secure() -> bool:
    """Return effective cookie secure flag."""
    # Browsers require Secure for SameSite=None.
    return settings.auth_cookie_secure or settings.auth_cookie_samesite == "none"


def _set_auth_cookies(response: Response, access_token: str, refresh_token: str) -> None:
    """Set access/refresh tokens as httpOnly cookies."""
    if not settings.auth_cookie_enabled:
        return

    common_kwargs = {
        "httponly": True,
        "secure": _cookie_secure(),
        "samesite": settings.auth_cookie_samesite,
        "path": "/",
        "domain": settings.auth_cookie_domain,
    }

    response.set_cookie(
        key=settings.auth_cookie_access_name,
        value=access_token,
        max_age=settings.access_token_expire_minutes * 60,
        **common_kwargs,
    )
    response.set_cookie(
        key=settings.auth_cookie_refresh_name,
        value=refresh_token,
        max_age=settings.refresh_token_expire_days * 24 * 60 * 60,
        **common_kwargs,
    )

    if settings.auth_cookie_csrf_enabled:
        response.set_cookie(
            key=settings.auth_cookie_csrf_name,
            value=generate_csrf_token(),
            max_age=settings.refresh_token_expire_days * 24 * 60 * 60,
            **csrf_cookie_headers(),
        )


def _clear_auth_cookies(response: Response) -> None:
    """Clear auth cookies on logout."""
    if not settings.auth_cookie_enabled:
        return

    response.delete_cookie(
        key=settings.auth_cookie_access_name,
        path="/",
        domain=settings.auth_cookie_domain,
    )
    response.delete_cookie(
        key=settings.auth_cookie_refresh_name,
        path="/",
        domain=settings.auth_cookie_domain,
    )
    response.delete_cookie(
        key=settings.auth_cookie_csrf_name,
        **clear_csrf_cookie_headers(),
    )


async def _send_reset_email(email: str, token: str):
    """Envia o e-mail de redefinição.

    Era um stub: o corpo inteiro era um `logger.info`, e em produção nada saía.
    A resposta da rota dizia "a reset link has been sent" para um link que não
    tinha sido enviado, e quem esquecia a senha não recuperava a conta.

    Em desenvolvimento o token continua indo para o log — é o que permite testar
    o fluxo sem servidor de e-mail. Fora dele, sem SMTP configurado, o serviço
    registra WARNING dizendo que o envio não aconteceu, em vez de deixar a
    impressão de que funcionou.
    """
    if settings.debug:
        logger.info("[DEV] Password reset token for %s: %s", email, token)
    await enviar_redefinicao_de_senha(email, token)


async def _verify_google_id_token(id_token: str) -> dict:
    """Verify Google id_token using tokeninfo endpoint."""
    if not id_token:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Google id_token is required",
        )

    # A checagem de `aud` abaixo só roda se houver client id configurado. Se a
    # ausência de configuração fosse tolerada fora do desenvolvimento local,
    # qualquer id_token assinado pelo Google — inclusive um emitido para o app
    # OAuth de um atacante — passaria: `iss`, assinatura e `email_verified` são
    # legítimos nele. É por isso que a documentação do Google trata `aud` como
    # obrigatório. O gate era `settings.debug`, cujo default é `True`: bastava
    # um staging sem `DEBUG=false` para o login social virar takeover por
    # e-mail. Agora o gate é o ambiente, e só o de desenvolvimento.
    if not settings.google_oauth_client_ids and not is_local_env(settings.app_env):
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Google OAuth is not configured on server",
        )

    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            response = await client.get(
                "https://oauth2.googleapis.com/tokeninfo",
                params={"id_token": id_token},
            )
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Google token verification unavailable",
        ) from exc

    if response.status_code != 200:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Google token",
        )

    payload = response.json()

    issuer = payload.get("iss")
    if issuer not in {"accounts.google.com", "https://accounts.google.com"}:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Google token issuer",
        )

    audience = payload.get("aud")
    if settings.google_oauth_client_ids and audience not in settings.google_oauth_client_ids:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Google token audience",
        )

    try:
        expires_at = int(payload.get("exp", "0"))
    except (TypeError, ValueError):
        expires_at = 0

    if expires_at <= int(datetime.now(UTC).timestamp()):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Expired Google token",
        )

    if not payload.get("sub"):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Google token payload",
        )

    return payload


async def _verify_social_identity(provider: str, id_token: str | None) -> dict:
    """Verify social identity token by provider.

    For now, only Google is enabled server-side.
    """
    if provider == "google":
        return await _verify_google_id_token(id_token or "")

    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail=f"{provider.capitalize()} login is not enabled on server",
    )


# ── Endpoints ──


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
@auth_rate_limit
async def register(
    request: Request,
    response: Response,
    data: RegisterRequest,
    session: AsyncSession = Depends(get_session),
):
    """Create a new user account."""
    normalized_email = data.email.strip().lower()
    existing = await session.execute(select(UserModel).where(UserModel.email == normalized_email))
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        )

    user_id = f"usr_{uuid.uuid4().hex[:12]}"
    user = UserModel(
        id=user_id,
        name=data.name,
        email=normalized_email,
        password_hash=hash_password(data.password),
        device_id=data.device_id,
    )

    session.add(user)
    await session.commit()
    await session.refresh(user)

    access_token = create_access_token({"sub": user.id})
    refresh_token = create_refresh_token({"sub": user.id})
    _set_auth_cookies(response, access_token, refresh_token)

    return AuthResponse(
        user=_user_to_response(user),
        tokens=TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=3600,
        ),
    )


@router.post("/login", response_model=AuthResponse)
@auth_rate_limit
async def login(
    request: Request,
    response: Response,
    data: LoginRequest,
    session: AsyncSession = Depends(get_session),
):
    """Authenticate user and return tokens."""
    normalized_email = data.email.strip().lower()
    result = await session.execute(select(UserModel).where(UserModel.email == normalized_email))
    user = result.scalar_one_or_none()

    if not user or not verify_password(data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    if data.device_id and data.device_id != user.device_id:
        user.device_id = data.device_id
        await session.commit()

    access_token = create_access_token({"sub": user.id})
    refresh_token = create_refresh_token({"sub": user.id})
    _set_auth_cookies(response, access_token, refresh_token)

    return AuthResponse(
        user=_user_to_response(user),
        tokens=TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=3600,
        ),
    )


@router.post("/social-login", response_model=AuthResponse)
@auth_rate_limit
async def social_login(
    request: Request,
    response: Response,
    data: SocialLoginRequest,
    session: AsyncSession = Depends(get_session),
):
    """Authenticate with social provider and return app JWT tokens."""
    provider_user_id = data.provider_user_id
    resolved_email = data.email.strip().lower() if data.email else None
    display_name = data.name or f"Usuário {data.provider.capitalize()}"
    avatar_url = data.avatar_url

    provider_payload = await _verify_social_identity(data.provider, data.id_token)
    provider_user_id = str(provider_payload.get("sub"))

    if data.provider_user_id and data.provider_user_id != provider_user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"{data.provider.capitalize()} account mismatch",
        )

    if data.provider == "google":
        google_payload = provider_payload
        verified_email = google_payload.get("email")
        if verified_email and str(google_payload.get("email_verified", "")).lower() not in {"true", "1"}:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Google email is not verified",
            )

        resolved_email = (
            str(verified_email).strip().lower()
            if verified_email
            else (resolved_email or f"google_{provider_user_id}@social.ironlog.local")
        )
        display_name = data.name or str(google_payload.get("name") or "Usuário Google")
        avatar_url = data.avatar_url or google_payload.get("picture")
    else:
        resolved_email = resolved_email or f"{data.provider}_{provider_user_id}@social.ironlog.local"

    result = await session.execute(select(UserModel).where(UserModel.email == resolved_email))
    user = result.scalar_one_or_none()

    if user is None:
        user_id = f"usr_{uuid.uuid4().hex[:12]}"
        display_name = data.name or f"Usuário {data.provider.capitalize()}"
        user = UserModel(
            id=user_id,
            name=display_name,
            email=resolved_email,
            password_hash=hash_password(uuid.uuid4().hex),
            avatar_url=avatar_url,
            device_id=data.device_id,
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
    else:
        needs_update = False
        if data.name and data.name != user.name:
            user.name = data.name
            needs_update = True
        if avatar_url is not None and avatar_url != user.avatar_url:
            user.avatar_url = avatar_url
            needs_update = True
        if data.device_id and data.device_id != user.device_id:
            user.device_id = data.device_id
            needs_update = True

        if needs_update:
            await session.commit()
            await session.refresh(user)

    access_token = create_access_token({"sub": user.id})
    refresh_token = create_refresh_token({"sub": user.id})
    _set_auth_cookies(response, access_token, refresh_token)

    return AuthResponse(
        user=_user_to_response(user),
        tokens=TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=3600,
        ),
    )


@router.post("/refresh", response_model=TokensResponse)
@auth_rate_limit
async def refresh(
    request: Request,
    response: Response,
    data: RefreshRequest | None = None,
    session: AsyncSession = Depends(get_session),
):
    """Refresh access token using a valid refresh token."""
    refresh_token = None
    using_cookie_auth = False
    if data:
        refresh_token = data.refresh_token
    if not refresh_token and settings.auth_cookie_enabled:
        refresh_token = request.cookies.get(settings.auth_cookie_refresh_name)
        using_cookie_auth = bool(refresh_token)

    if not refresh_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing refresh token",
        )

    enforce_csrf(request, using_cookie_auth=using_cookie_auth)

    payload = decode_token(refresh_token)

    if payload is None or payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
        )

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
        )

    result = await session.execute(select(UserModel).where(UserModel.id == user_id))
    if result.scalar_one_or_none() is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )

    new_access_token = create_access_token({"sub": user_id})
    new_refresh_token = create_refresh_token({"sub": user_id})
    _set_auth_cookies(response, new_access_token, new_refresh_token)

    return TokensResponse(
        access_token=new_access_token,
        refresh_token=new_refresh_token,
        expires_in=3600,
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    response: Response,
    user: UserModel = Depends(get_current_user),
):
    """Revoke current token.

    JWT is stateless. For MVP, client discards tokens.
    Future: add Redis-backed token blacklist.
    """
    _clear_auth_cookies(response)
    return None


@router.post("/forgot-password", response_model=MessageResponse)
@auth_rate_limit
async def forgot_password(
    request: Request,
    response: Response,
    data: ForgotPasswordRequest,
    background_tasks: BackgroundTasks,
    session: AsyncSession = Depends(get_session),
):
    """Request password reset email."""
    normalized_email = data.email.strip().lower()
    result = await session.execute(select(UserModel).where(UserModel.email == normalized_email))
    user = result.scalar_one_or_none()

    if not user:
        # Don't reveal if email exists
        return MessageResponse(message="If the email exists, a reset link has been sent")

    # Generate reset token
    reset_token = uuid.uuid4().hex
    token_hash = hashlib.sha256(reset_token.encode()).hexdigest()

    # Invalidate previous active reset tokens for this user before issuing a new one.
    await session.execute(
        update(PasswordResetToken)
        .where(
            PasswordResetToken.user_id == user.id,
            PasswordResetToken.used.is_(False),
        )
        .values(used=True)
    )

    reset_entry = PasswordResetToken(
        id=f"prt_{uuid.uuid4().hex[:8]}",
        user_id=user.id,
        token_hash=token_hash,
        expires_at=PasswordResetToken.generate_expires(),
    )

    session.add(reset_entry)
    await session.commit()

    # Send email asynchronously
    background_tasks.add_task(_send_reset_email, user.email, reset_token)

    return MessageResponse(message="If the email exists, a reset link has been sent")


@router.post("/reset-password", response_model=MessageResponse)
@auth_rate_limit
async def reset_password(
    request: Request,
    response: Response,
    data: ResetPasswordRequest,
    session: AsyncSession = Depends(get_session),
):
    """Reset password with token."""
    token_hash = hashlib.sha256(data.token.encode()).hexdigest()

    result = await session.execute(
        select(PasswordResetToken).where(
            PasswordResetToken.token_hash == token_hash,
            PasswordResetToken.used.is_(False),
            PasswordResetToken.expires_at > utc_now_naive(),
        )
    )
    reset_entry = result.scalar_one_or_none()

    if not reset_entry:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired reset token",
        )

    # Update password
    user_result = await session.execute(select(UserModel).where(UserModel.id == reset_entry.user_id))
    user = user_result.scalar_one_or_none()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    user.password_hash = hash_password(data.new_password)
    reset_entry.used = True

    await session.commit()

    return MessageResponse(message="Password reset successfully")
