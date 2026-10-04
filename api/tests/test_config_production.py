"""Production safety validation of Settings."""

import pytest
from pydantic import ValidationError

from app.core.config import Settings

SAFE = {
    "app_env": "production",
    "debug": False,
    "secret_key": "x" * 48,
    "minio_access_key": "prod-user",
    "minio_secret_key": "prod-secret-value",
    "runtime_schema_sync": False,
    "auth_cookie_secure": True,
    "cors_origins": ["https://dashboard.example.com"],
    "seed_dashboard_admin_email": "owner@example.com",
    "seed_dashboard_admin_password": "a-strong-password-123",
}


def _build(**overrides):
    return Settings(_env_file=None, **{**SAFE, **overrides})


def test_safe_production_settings_are_accepted():
    assert _build().app_env == "production"


@pytest.mark.parametrize(
    "override",
    [
        {"debug": True},
        {"secret_key": "dev-secret-key-change-in-production"},
        {"secret_key": "short"},
        {"minio_secret_key": "minioadmin123"},
        {"minio_access_key": "admin"},
        {"runtime_schema_sync": True},
        {"auth_cookie_secure": False},
        {"cors_origins": ["http://localhost:3000"]},
        {"seed_dashboard_admin_password": "ChangeMe123!"},
    ],
)
def test_insecure_production_settings_are_rejected(override):
    with pytest.raises(ValidationError):
        _build(**override)


def test_development_defaults_still_work():
    assert Settings(_env_file=None).app_env == "development"
