"""Tests for IronLog API core modules."""

from starlette.requests import Request

from app.core.config import Settings
from app.core.errors import (
    APIError,
    create_error_response,
    not_found_error,
    premium_required_error,
    validation_error,
)
from app.core.pagination import decode_cursor, encode_cursor, paginate_query
from app.core.rate_limiter import _rate_limit_key


class TestPagination:
    """Test cursor-based pagination utilities."""

    def test_encode_decode_cursor(self):
        """Test cursor encoding and decoding."""
        original = {"id": "test_123"}
        encoded = encode_cursor("test_123")
        decoded = decode_cursor(encoded)
        assert decoded == original

    def test_paginate_first_page(self):
        """Test first page pagination."""
        items = [{"id": str(i), "name": f"Item {i}"} for i in range(10)]
        paginated, pagination = paginate_query(items, limit=3)

        assert len(paginated) == 3
        assert pagination.has_next_page is True
        assert pagination.has_previous_page is False
        assert pagination.cursor is not None
        assert pagination.limit == 3

    def test_paginate_last_page(self):
        """Test last page pagination."""
        items = [{"id": str(i), "name": f"Item {i}"} for i in range(5)]
        # Get cursor from first page
        _, first_page = paginate_query(items, limit=3)

        # Get second page
        paginated, pagination = paginate_query(items, limit=3, cursor=first_page.cursor)

        assert len(paginated) == 2
        assert pagination.has_next_page is False
        assert pagination.has_previous_page is True

    def test_paginate_empty_list(self):
        """Test pagination with empty list."""
        paginated, pagination = paginate_query([], limit=5)
        assert len(paginated) == 0
        assert pagination.has_next_page is False


class TestErrors:
    """Test error response utilities."""

    def test_not_found_error(self):
        """Test NOT_FOUND error creation."""
        error = not_found_error("User")
        assert error.status_code == 404
        assert "detail" in dir(error)

    def test_validation_error(self):
        """Test VALIDATION_ERROR creation."""
        error = validation_error("Invalid input", details=[{"field": "name"}])
        assert error.status_code == 422

    def test_error_response_structure(self):
        """Test error response has correct structure."""
        response = create_error_response(
            code=APIError.NOT_FOUND,
            message="Resource not found",
            status_code=404,
        )
        assert response["success"] is False
        assert response["error"]["code"] == APIError.NOT_FOUND
        assert "timestamp" in response["error"]

    def test_premium_required_error_custom_message(self):
        """Test PREMIUM_REQUIRED supports custom message details."""
        error = premium_required_error("Subscription expired")
        assert error.status_code == 402
        assert error.detail["error"]["message"] == "Subscription expired"


class TestConfig:
    """Test settings parsing edge-cases."""

    def test_debug_accepts_release_string(self):
        """String `release` should map to debug False."""
        settings = Settings(debug="release")
        assert settings.debug is False

    def test_debug_accepts_dev_string(self):
        """String `dev` should map to debug True."""
        settings = Settings(debug="dev")
        assert settings.debug is True

    def test_custom_rate_limit_settings(self):
        """Rate-limit settings should accept custom values."""
        settings = Settings(
            rate_limit_per_minute=120,
            auth_rate_limit="8/minute",
            sync_rate_limit="90/minute",
            admin_rate_limit="20/minute",
        )
        assert settings.rate_limit_per_minute == 120
        assert settings.auth_rate_limit == "8/minute"
        assert settings.sync_rate_limit == "90/minute"
        assert settings.admin_rate_limit == "20/minute"


class TestRateLimiterKey:
    """Test key generation for rate limiter identity."""

    @staticmethod
    def _request(
        *,
        authorization: str | None = None,
        forwarded_for: str | None = None,
        client_ip: str = "127.0.0.1",
    ) -> Request:
        headers: list[tuple[bytes, bytes]] = []
        if authorization:
            headers.append((b"authorization", authorization.encode("utf-8")))
        if forwarded_for:
            headers.append((b"x-forwarded-for", forwarded_for.encode("utf-8")))

        scope = {
            "type": "http",
            "method": "GET",
            "path": "/",
            "headers": headers,
            "client": (client_ip, 12345),
        }
        return Request(scope)

    def test_uses_bearer_token_when_available(self):
        request = self._request(
            authorization="Bearer my-secret-token",
            client_ip="10.1.1.1",
        )
        key = _rate_limit_key(request)
        assert key.startswith("token:")
        assert key == _rate_limit_key(request)

    def test_falls_back_to_forwarded_for(self):
        request = self._request(forwarded_for="203.0.113.99, 10.0.0.1")
        key = _rate_limit_key(request)
        assert key == "ip:203.0.113.99"

    def test_falls_back_to_client_ip(self):
        request = self._request(client_ip="192.0.2.10")
        key = _rate_limit_key(request)
        assert key == "ip:192.0.2.10"


class TestDatabaseUrlNormalization:
    """A URL do banco chega de fontes que não conhecem drivers do SQLAlchemy.

    Heroku, Railway, Render e Fly entregam `DATABASE_URL` como `postgres://`
    ou `postgresql://`. A engine da aplicação é assíncrona e recusa driver
    síncrono com `InvalidRequestError`, matando a API no boot — com uma
    mensagem que não menciona a variável de ambiente.
    """

    @staticmethod
    def _normalize(url: str) -> str:
        from app.core.config import Settings

        return Settings.ensure_async_driver(url)

    @staticmethod
    def _normalize_sync(url: str) -> str:
        from app.core.config import Settings

        return Settings.ensure_sync_driver(url)

    def test_postgres_curto_ganha_asyncpg(self):
        assert self._normalize("postgres://u:p@h/db") == "postgresql+asyncpg://u:p@h/db"

    def test_postgresql_sem_driver_ganha_asyncpg(self):
        assert self._normalize("postgresql://u:p@h/db") == "postgresql+asyncpg://u:p@h/db"

    def test_url_ja_correta_fica_intacta(self):
        url = "postgresql+asyncpg://u:p@h/db"
        assert self._normalize(url) == url

    def test_sqlite_sem_driver_ganha_aiosqlite(self):
        assert self._normalize("sqlite:///x.db") == "sqlite+aiosqlite:///x.db"

    def test_espacos_nas_pontas_sao_removidos(self):
        assert self._normalize("  postgresql://u:p@h/db  ") == "postgresql+asyncpg://u:p@h/db"

    def test_url_sincrona_perde_o_driver_async(self):
        """O Alembic usa engine síncrona; asyncpg ali quebraria as migrations."""
        assert self._normalize_sync("postgresql+asyncpg://u:p@h/db") == "postgresql://u:p@h/db"
        assert self._normalize_sync("postgres://u:p@h/db") == "postgresql://u:p@h/db"
