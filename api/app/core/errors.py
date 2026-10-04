"""IronLog API — Standardized Error Codes per API_PLAN spec."""

from datetime import UTC

from fastapi import HTTPException, status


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
