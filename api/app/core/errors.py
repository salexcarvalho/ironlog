"""IronLog API — Standardized Error Codes per API_PLAN spec."""

from datetime import UTC, datetime

from fastapi import HTTPException, status
from minio.error import S3Error

from app.core.logger import logger

try:
    from urllib3.exceptions import HTTPError as _Urllib3HTTPError
except ImportError:  # pragma: no cover - urllib3 vem junto com o SDK do MinIO
    _Urllib3HTTPError = OSError  # type: ignore[misc,assignment]

# As rotas de upload pegavam só `S3Error`, que é a resposta do servidor MinIO a
# um pedido que chegou. Storage inacessível não produz `S3Error`: o SDK esgota
# os retries e levanta `MaxRetryError` do urllib3. Essa passava direto, virava
# 500 cru sem envelope e sem `requestId`, e o dashboard, que lê o envelope,
# quebrava na resposta. `StorageService._ensure_bucket` já tratava o caso — o
# reconhecimento existia em um lugar do código e faltava no outro.
ERROS_DE_STORAGE: tuple[type[BaseException], ...] = (S3Error, OSError, _Urllib3HTTPError)


class APIError:
    """Standardized error codes matching API_PLAN specification."""

    # Auth errors
    AUTH_REQUIRED = "AUTH_REQUIRED"
    TOKEN_EXPIRED = "TOKEN_EXPIRED"
    INVALID_TOKEN = "INVALID_TOKEN"
    INVALID_CREDENTIALS = "INVALID_CREDENTIALS"

    # Permission errors
    INSUFFICIENT_PERMISSIONS = "INSUFFICIENT_PERMISSIONS"
    PREMIUM_REQUIRED = "PREMIUM_REQUIRED"
    MISSING_TENANT = "MISSING_TENANT"
    TENANT_ACCESS_DENIED = "TENANT_ACCESS_DENIED"
    PERMISSION_DENIED = "PERMISSION_DENIED"

    # Resource errors
    NOT_FOUND = "NOT_FOUND"
    CONFLICT = "CONFLICT"
    ALREADY_EXISTS = "ALREADY_EXISTS"

    # Validation errors
    VALIDATION_ERROR = "VALIDATION_ERROR"
    INVALID_REQUEST = "INVALID_REQUEST"

    # Rate limiting
    RATE_LIMITED = "RATE_LIMITED"

    # Sync errors
    SYNC_CONFLICT = "SYNC_CONFLICT"

    # Server errors
    INTERNAL_ERROR = "INTERNAL_ERROR"
    SERVICE_UNAVAILABLE = "SERVICE_UNAVAILABLE"


def create_error_response(
    code: str,
    message: str,
    status_code: int,
    details: list[dict] | None = None,
    request_id: str | None = None,
) -> dict:
    """Create a standardized error response matching API_PLAN spec."""
    error = {
        "success": False,
        "error": {
            "code": code,
            "message": message,
        },
    }

    if details:
        error["error"]["details"] = details

    if request_id:
        error["error"]["requestId"] = request_id

    from datetime import datetime

    error["error"]["timestamp"] = datetime.now(UTC).isoformat()

    return error


def auth_required_error(detail: str = "Authentication required") -> HTTPException:
    """Raise AUTH_REQUIRED error."""
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=create_error_response(
            code=APIError.AUTH_REQUIRED,
            message=detail,
            status_code=status.HTTP_401_UNAUTHORIZED,
        ),
    )


def token_expired_error() -> HTTPException:
    """Raise TOKEN_EXPIRED error."""
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=create_error_response(
            code=APIError.TOKEN_EXPIRED,
            message="Token has expired, please refresh",
            status_code=status.HTTP_401_UNAUTHORIZED,
        ),
    )


def not_found_error(resource: str = "Resource") -> HTTPException:
    """Raise NOT_FOUND error."""
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=create_error_response(
            code=APIError.NOT_FOUND,
            message=f"{resource} not found",
            status_code=status.HTTP_404_NOT_FOUND,
        ),
    )


def validation_error(message: str, details: list[dict] | None = None) -> HTTPException:
    """Raise VALIDATION_ERROR."""
    return HTTPException(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        detail=create_error_response(
            code=APIError.VALIDATION_ERROR,
            message=message,
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            details=details,
        ),
    )


def conflict_error(message: str) -> HTTPException:
    """Raise CONFLICT error."""
    return HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail=create_error_response(
            code=APIError.CONFLICT,
            message=message,
            status_code=status.HTTP_409_CONFLICT,
        ),
    )


def rate_limited_error(retry_after: int = 60) -> HTTPException:
    """Raise RATE_LIMITED error."""
    return HTTPException(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        detail=create_error_response(
            code=APIError.RATE_LIMITED,
            message="Too many requests. Please try again later.",
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        ),
        headers={"Retry-After": str(retry_after)},
    )


def premium_required_error(detail: str = "This feature requires a Premium subscription") -> HTTPException:
    """Raise PREMIUM_REQUIRED error."""
    return HTTPException(
        status_code=status.HTTP_402_PAYMENT_REQUIRED,
        detail=create_error_response(
            code=APIError.PREMIUM_REQUIRED,
            message=detail,
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
        ),
    )


def missing_tenant_error() -> HTTPException:
    """Raise MISSING_TENANT error."""
    return HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail=create_error_response(
            code=APIError.MISSING_TENANT,
            message="X-Gym-Id header is required for management endpoints",
            status_code=status.HTTP_400_BAD_REQUEST,
        ),
    )


def tenant_access_denied_error(gym_id: str | None = None) -> HTTPException:
    """Raise TENANT_ACCESS_DENIED error."""
    message = "You do not have access to this gym"
    if gym_id:
        message = f"You do not have access to gym '{gym_id}'"
    return HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail=create_error_response(
            code=APIError.TENANT_ACCESS_DENIED,
            message=message,
            status_code=status.HTTP_403_FORBIDDEN,
        ),
    )


def permission_denied_error(resource: str, action: str) -> HTTPException:
    """Raise PERMISSION_DENIED error."""
    return HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail=create_error_response(
            code=APIError.PERMISSION_DENIED,
            message=f"Permission '{action}' on '{resource}' is required",
            status_code=status.HTTP_403_FORBIDDEN,
        ),
    )


# ── Status → default error code mapping ──
#
# Endpoints that raise a bare ``HTTPException(status_code=..., detail="msg")``
# still have to satisfy the documented error contract, so map the status to the
# closest standardized code when no explicit one was supplied.
_STATUS_CODE_MAP: dict[int, str] = {
    400: APIError.INVALID_REQUEST,
    401: APIError.AUTH_REQUIRED,
    402: APIError.PREMIUM_REQUIRED,
    403: APIError.PERMISSION_DENIED,
    404: APIError.NOT_FOUND,
    409: APIError.CONFLICT,
    422: APIError.VALIDATION_ERROR,
    429: APIError.RATE_LIMITED,
    500: APIError.INTERNAL_ERROR,
    503: APIError.SERVICE_UNAVAILABLE,
}


def default_code_for_status(status_code: int) -> str:
    """Return the standardized error code that matches ``status_code``."""
    if status_code in _STATUS_CODE_MAP:
        return _STATUS_CODE_MAP[status_code]
    return APIError.INTERNAL_ERROR if status_code >= 500 else APIError.INVALID_REQUEST


def normalize_error_detail(detail, status_code: int, request_id: str | None = None) -> dict:
    """Coerce any ``HTTPException.detail`` into the documented error envelope.

    Helpers in this module already build ``{"success": False, "error": {...}}``,
    but FastAPI nests that under ``{"detail": ...}``, which hides ``error.code``
    from clients. Returning the envelope directly keeps the contract in
    ``API_PLAN``/``SPECS`` §4 intact for both helper-built and bare exceptions.
    """
    if isinstance(detail, dict) and "error" in detail and isinstance(detail["error"], dict):
        envelope = {"success": False, "error": dict(detail["error"])}
    else:
        if isinstance(detail, dict):
            message = str(detail.get("message") or detail.get("detail") or detail)
        else:
            message = str(detail) if detail is not None else "Request failed"
        envelope = {
            "success": False,
            "error": {
                "code": default_code_for_status(status_code),
                "message": message,
            },
        }

    if request_id:
        envelope["error"].setdefault("requestId", request_id)
    envelope["error"].setdefault("timestamp", datetime.now(UTC).isoformat())
    return envelope


def storage_error(operacao: str, exc: Exception) -> HTTPException:
    """Erro de storage: detalhe completo no log, mensagem genérica na resposta.

    Oito rotas de upload faziam `detail=f"Erro ao salvar X: {exc}"`. A mensagem
    de um `S3Error` do MinIO carrega o nome do bucket, o recurso, o `request_id`,
    o `host_id` e o código da falha — que distingue credencial inválida de
    bucket ausente de acesso negado. Isso ia para quem disparasse o upload;
    no caso do avatar, qualquer usuário autenticado.

    O detalhe continua existindo, no log do servidor, que é onde serve para
    depurar.
    """
    logger.error("Falha de storage em %s: %s", operacao, exc, exc_info=exc)
    return HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail=create_error_response(
            code=APIError.INTERNAL_ERROR,
            message=f"Erro ao salvar {operacao}. Tente novamente.",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        ),
    )
