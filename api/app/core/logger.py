"""IronLog API — Structured Logging.

Provides consistent logging across the API with request context.
"""

import logging
import sys
from datetime import datetime, timezone

# ── Logger Setup ──


def setup_logger(name: str = "ironlog", level: int = logging.INFO) -> logging.Logger:
    """Create a structured logger with JSON-like formatting."""
    logger = logging.getLogger(name)
    logger.setLevel(level)

    # Avoid duplicate handlers
    if logger.handlers:
        return logger

    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(level)

    # Structured format
    formatter = logging.Formatter(
        fmt='{"time":"%(asctime)s","level":"%(levelname)s","logger":"%(name)s","message":"%(message)s"}',
        datefmt="%Y-%m-%dT%H:%M:%S",
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)

    return logger


# ── Request Logger ──


class RequestLogger:
    """Log HTTP requests with timing and status."""

    def __init__(self, logger: logging.Logger):
        self.logger = logger

    def log_request(self, method: str, path: str, status_code: int, duration: float, request_id: str):
        """Log a completed HTTP request."""
        level = logging.WARNING if status_code >= 400 else logging.INFO

        self.logger.log(
            level,
            f"{method} {path} {status_code} {duration:.3f}s id={request_id}",
            extra={
                "method": method,
                "path": path,
                "status_code": status_code,
                "duration": duration,
                "request_id": request_id,
            },
        )

    def log_error(self, error: Exception, request_id: str, context: dict | None = None):
        """Log an error with context."""
        self.logger.error(
            f"Error: {type(error).__name__}: {error} id={request_id}",
            exc_info=True,
            extra={
                "error_type": type(error).__name__,
                "error_message": str(error),
                "request_id": request_id,
                **(context or {}),
            },
        )


# ── Global Logger ──

logger = setup_logger()
request_logger = RequestLogger(logger)
