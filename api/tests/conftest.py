"""IronLog API — Shared test fixtures and MinIO mock.

Mocks the MinIO/storage module at import time so that importing
``app.main`` does not require a running MinIO server.

Also provides a ``fresh_client`` fixture that resets the rate-limiter
state before each test so integration tests don't hit 429 errors caused
by shared test-client IP address accumulation.
"""

from __future__ import annotations

import asyncio
import atexit
import contextlib
import os
import sys
import tempfile
import types
from unittest.mock import MagicMock, patch

import pytest

# ── Hermetic test database ──
#
# Without this the suite runs against ``./ironlog-dev.db``, a checked-out dev
# database. Tests then depend on (and pollute) leftover rows from previous runs
# — the source of "UNIQUE constraint failed" errors on fixed-id seed data.
# Point the app at a throwaway SQLite file before ``app.core.config`` is
# imported, so ``Settings`` picks it up from the environment.

_TEST_DB_FD, _TEST_DB_PATH = tempfile.mkstemp(prefix="ironlog-test-", suffix=".db")
os.close(_TEST_DB_FD)
os.environ.setdefault("DATABASE_URL", f"sqlite+aiosqlite:///{_TEST_DB_PATH}")
os.environ.setdefault("DATABASE_URL_SYNC", f"sqlite:///{_TEST_DB_PATH}")
# A suíte roda com mais de um event loop; com PostgreSQL o pool devolveria
# conexões asyncpg presas ao loop errado ("attached to a different loop").
os.environ.setdefault("DATABASE_USE_NULL_POOL", "true")


@atexit.register
def _remove_test_db() -> None:
    with contextlib.suppress(OSError):
        os.unlink(_TEST_DB_PATH)


# ── Shared event loop for sync tests ──
#
# Several tests reach the async DB layer from sync test functions. On Python
# 3.12 ``asyncio.get_event_loop()`` raises when no loop is set in the main
# thread. The engine also uses ``AsyncAdaptedQueuePool``, so a fresh loop per
# call (``asyncio.run``) would hand back connections bound to a dead loop.
# One dedicated loop reused for the whole session satisfies both constraints.

_SESSION_LOOP: asyncio.AbstractEventLoop | None = None


def run_async(coro):
    """Run ``coro`` on the session-wide event loop and return its result."""
    global _SESSION_LOOP
    if _SESSION_LOOP is None or _SESSION_LOOP.is_closed():
        _SESSION_LOOP = asyncio.new_event_loop()
    asyncio.set_event_loop(_SESSION_LOOP)
    return _SESSION_LOOP.run_until_complete(coro)


# ── Mock MinIO / storage before any app import ──


def _make_storage_mock() -> MagicMock:
    """Return a fully stubbed StorageService instance."""
    mock = MagicMock()
    mock.upload_file.return_value = "http://localhost:9000/ironlog-media/test.jpg"
    mock.upload_to.return_value = "http://localhost:9000/ironlog-media/test.jpg"
    # `upload_and_resize` devolve {sufixo: url}; sem configurar, o MagicMock
    # padrão chega ao response_model do endpoint e falha a validação do Pydantic
    # por não ser string — erro de mock, não de produção.
    mock.upload_and_resize.return_value = {
        "default": "http://localhost:9000/ironlog-media/test.png",
        "-192": "http://localhost:9000/ironlog-media/test-192.png",
        "-512": "http://localhost:9000/ironlog-media/test-512.png",
    }
    mock.update_manifest.return_value = "http://localhost:9000/ironlog-media/manifest.json"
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

    from app.core.rate_limiter import limiter
    from app.main import app

    limiter.reset()
    with TestClient(app) as client:
        yield client


@pytest.fixture(autouse=True)
def _reset_rate_limiter():
    """Reset the shared slowapi limiter before every test.

    ``app.core.rate_limiter.limiter`` is a module-level singleton with
    in-memory storage keyed by client IP. Every ``TestClient`` uses the
    same IP, so counters accumulate across the whole session and unrelated
    tests start receiving 429 instead of their expected status. Resetting
    per test keeps files independent regardless of execution order.
    """
    try:
        from app.core.rate_limiter import limiter
    except Exception:  # pragma: no cover - app deps unavailable in some envs
        yield
        return

    limiter.reset()
    yield
    limiter.reset()


@pytest.fixture(scope="session", autouse=True)
def _bootstrap_test_schema(_mock_minio_session):
    """Create the schema on the throwaway test database.

    Tests that hit the DB directly (without going through a ``TestClient``
    lifespan) previously relied on the checked-out ``ironlog-dev.db`` already
    having tables. With a hermetic database the schema has to be created up
    front, once per session.
    """
    from app.core.database import init_db

    run_async(init_db())
    yield
