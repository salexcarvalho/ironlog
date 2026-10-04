"""IronLog API — Shared test fixtures and MinIO mock.

Mocks the MinIO/storage module at import time so that importing
``app.main`` does not require a running MinIO server.

Also provides a ``fresh_client`` fixture that resets the rate-limiter
state before each test so integration tests don't hit 429 errors caused
by shared test-client IP address accumulation.
"""

from __future__ import annotations

import os
import sys
import types
from unittest.mock import MagicMock, patch

import pytest

# Relax rate limits for the whole suite (must happen before ``app`` is imported).
for _name in ("RATE_LIMIT_PER_MINUTE", "AUTH_RATE_LIMIT", "SYNC_RATE_LIMIT", "ADMIN_RATE_LIMIT"):
    os.environ.setdefault(_name, "100000/minute" if _name != "RATE_LIMIT_PER_MINUTE" else "100000")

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


@pytest.fixture(scope="session", autouse=True)
def _prepare_database(_mock_minio_session):
    """Create tables + reference data once, so tests don't depend on running order.

    Several suites use the DB directly (without starting the app lifespan).
    """
    import asyncio

    from app.core.database import init_db, seed_core_reference_data

    async def _setup():
        await init_db()
        await seed_core_reference_data()

    loop = asyncio.new_event_loop()
    try:
        loop.run_until_complete(_setup())
    finally:
        loop.close()
    yield


@pytest.fixture()
def fresh_client():
    """Return a TestClient with a clean rate-limiter state.

    Resets the in-memory slowapi storage before yielding so that
    integration tests that register/login users don't accumulate
    429 Too Many Requests errors across the test suite.
    """
    from fastapi.testclient import TestClient

    from app.core.rate_limiter import limiter
    from app.main import app

    limiter.reset()
    with TestClient(app) as client:
        yield client
