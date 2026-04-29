"""IronLog API — Shared test fixtures and MinIO mock.

Mocks the MinIO/storage module at import time so that importing
``app.main`` does not require a running MinIO server.

Also provides a ``fresh_client`` fixture that resets the rate-limiter
state before each test so integration tests don't hit 429 errors caused
by shared test-client IP address accumulation.
"""

from __future__ import annotations

import sys
import types
from unittest.mock import MagicMock, patch

import pytest


# ── Mock MinIO / storage before any app import ──


def _make_storage_mock() -> MagicMock:
    """Return a fully stubbed StorageService instance."""
    mock = MagicMock()
    mock.upload_file.return_value = "http://localhost:9000/ironlog-media/test.jpg"
    mock.upload_to.return_value = "http://localhost:9000/ironlog-media/test.jpg"
    mock.delete_file.return_value = None
    mock.delete_prefix.return_value = 0
    return mock


# Patch Minio constructor to avoid network call on StorageService.__init__.
# The patcher is started at session scope and cleaned up automatically.
_minio_patcher = patch("minio.Minio", autospec=True)


@pytest.fixture(scope="session", autouse=True)
def _mock_minio_session():
    """Start and stop the Minio mock for the entire test session."""
    _minio_patcher.start()
    yield
    _minio_patcher.stop()


# Patch the module-level ``storage`` singleton before app import
_storage_module = types.ModuleType("app.services.storage")
_storage_module.storage = _make_storage_mock()
_storage_module.StorageService = MagicMock(return_value=_make_storage_mock())
sys.modules["app.services.storage"] = _storage_module


# ── Fixtures ──


@pytest.fixture()
def fresh_client():
    """Return a TestClient with a clean rate-limiter state.

    Resets the in-memory slowapi storage before yielding so that
    integration tests that register/login users don't accumulate
    429 Too Many Requests errors across the test suite.
    """
    from fastapi.testclient import TestClient
    from app.main import app
    from app.core.rate_limiter import limiter

    limiter.reset()
    with TestClient(app) as client:
        yield client
