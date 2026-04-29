"""Extended unit tests for IronLog API core modules.

Covers gaps not addressed in test_core.py:
- datetime_utils helpers
- CSRF helpers (logic-layer, no HTTP)
- Remaining error response helpers
- Pagination edge cases
- premium.py helper functions
"""

from __future__ import annotations

from datetime import datetime, timezone
from unittest.mock import MagicMock

import pytest
from starlette.requests import Request

from app.core.datetime_utils import (
    parse_iso_to_naive_utc,
    utc_now_iso,
    utc_now_naive,
)
from app.core.csrf import generate_csrf_token, should_enforce_csrf
from app.core.errors import (
    APIError,
    auth_required_error,
    conflict_error,
    missing_tenant_error,
    permission_denied_error,
    rate_limited_error,
    tenant_access_denied_error,
    token_expired_error,
)
from app.core.pagination import decode_cursor, encode_cursor, paginate_query
from app.routers.premium import _estimate_1rm, _parse_ms_epoch, _period_start


# ── Datetime utilities ──


class TestDatetimeUtils:
    """Tests for app.core.datetime_utils."""

    def test_utc_now_naive_has_no_tzinfo(self):
        result = utc_now_naive()
        assert result.tzinfo is None

    def test_utc_now_naive_is_recent(self):
        before = datetime.now(timezone.utc).replace(tzinfo=None)
        result = utc_now_naive()
        after = datetime.now(timezone.utc).replace(tzinfo=None)
        assert before <= result <= after

    def test_utc_now_iso_is_string(self):
        result = utc_now_iso()
        assert isinstance(result, str)

    def test_utc_now_iso_contains_timezone_info(self):
        """ISO string should include offset so callers know it's UTC."""
        result = utc_now_iso()
        assert "+" in result or result.endswith("Z")

    def test_parse_iso_z_suffix(self):
        """'Z' suffix should be treated as UTC."""
        result = parse_iso_to_naive_utc("2024-01-15T12:30:00Z")
        assert result.tzinfo is None
        assert result == datetime(2024, 1, 15, 12, 30, 0)

    def test_parse_iso_plus_offset(self):
        """Offset +00:00 should parse to the same UTC value."""
        result = parse_iso_to_naive_utc("2024-01-15T12:30:00+00:00")
        assert result.tzinfo is None
        assert result == datetime(2024, 1, 15, 12, 30, 0)

    def test_parse_iso_positive_offset_converts(self):
        """UTC+03:00 noon is 09:00 UTC."""
        result = parse_iso_to_naive_utc("2024-06-01T12:00:00+03:00")
        assert result == datetime(2024, 6, 1, 9, 0, 0)

    def test_parse_iso_negative_offset_converts(self):
        """UTC-05:00 noon is 17:00 UTC."""
        result = parse_iso_to_naive_utc("2024-06-01T12:00:00-05:00")
        assert result == datetime(2024, 6, 1, 17, 0, 0)

    def test_parse_iso_naive_returned_as_is(self):
        """Naive datetime strings (no tz) are returned without modification."""
        result = parse_iso_to_naive_utc("2024-03-10T08:00:00")
        assert result == datetime(2024, 3, 10, 8, 0, 0)
        assert result.tzinfo is None


# ── CSRF helpers ──


class TestCsrfHelpers:
    """Tests for app.core.csrf utility functions."""

    def test_generate_csrf_token_is_non_empty_string(self):
        token = generate_csrf_token()
        assert isinstance(token, str)
        assert len(token) > 10

    def test_generate_csrf_token_is_unique(self):
        tokens = {generate_csrf_token() for _ in range(10)}
        assert len(tokens) == 10

    @staticmethod
    def _build_request(method: str = "GET", *, using_cookie_auth: bool = False) -> Request:
        scope = {
            "type": "http",
            "method": method,
            "path": "/",
            "headers": [],
            "client": ("127.0.0.1", 12345),
        }
        return Request(scope)

    def test_safe_method_never_enforced(self):
        """GET/HEAD/OPTIONS should never require CSRF regardless of auth method."""
        from app.core.config import settings

        original_cookie = settings.auth_cookie_enabled
        original_csrf = settings.auth_cookie_csrf_enabled
        try:
            settings.auth_cookie_enabled = True
            settings.auth_cookie_csrf_enabled = True
            for method in ("GET", "HEAD", "OPTIONS"):
                req = self._build_request(method)
                assert should_enforce_csrf(req, using_cookie_auth=True) is False
        finally:
            settings.auth_cookie_enabled = original_cookie
            settings.auth_cookie_csrf_enabled = original_csrf

    def test_bearer_auth_never_enforced(self):
        """Bearer-token auth (using_cookie_auth=False) never needs CSRF."""
        from app.core.config import settings

        original_cookie = settings.auth_cookie_enabled
        original_csrf = settings.auth_cookie_csrf_enabled
        try:
            settings.auth_cookie_enabled = True
            settings.auth_cookie_csrf_enabled = True
            req = self._build_request("POST")
            assert should_enforce_csrf(req, using_cookie_auth=False) is False
        finally:
            settings.auth_cookie_enabled = original_cookie
            settings.auth_cookie_csrf_enabled = original_csrf

    def test_csrf_disabled_globally_skips_enforcement(self):
        """When csrf feature flag is off, enforcement never triggers."""
        from app.core.config import settings

        original_csrf = settings.auth_cookie_csrf_enabled
        original_cookie = settings.auth_cookie_enabled
        try:
            settings.auth_cookie_csrf_enabled = False
            settings.auth_cookie_enabled = True
            req = self._build_request("POST")
            assert should_enforce_csrf(req, using_cookie_auth=True) is False
        finally:
            settings.auth_cookie_csrf_enabled = original_csrf
            settings.auth_cookie_enabled = original_cookie

    def test_cookie_auth_unsafe_method_enforced(self):
        """POST via cookie auth with CSRF enabled must be enforced."""
        from app.core.config import settings

        original_cookie = settings.auth_cookie_enabled
        original_csrf = settings.auth_cookie_csrf_enabled
        try:
            settings.auth_cookie_enabled = True
            settings.auth_cookie_csrf_enabled = True
            req = self._build_request("POST")
            assert should_enforce_csrf(req, using_cookie_auth=True) is True
        finally:
            settings.auth_cookie_enabled = original_cookie
            settings.auth_cookie_csrf_enabled = original_csrf


# ── Error helpers ──


class TestErrorHelpers:
    """Tests for remaining error factory functions in app.core.errors."""

    def test_auth_required_error(self):
        err = auth_required_error()
        assert err.status_code == 401
        assert err.detail["error"]["code"] == APIError.AUTH_REQUIRED

    def test_auth_required_error_custom_message(self):
        err = auth_required_error("Please log in first")
        assert err.detail["error"]["message"] == "Please log in first"

    def test_token_expired_error(self):
        err = token_expired_error()
        assert err.status_code == 401
        assert err.detail["error"]["code"] == APIError.TOKEN_EXPIRED

    def test_conflict_error(self):
        err = conflict_error("Resource already exists")
        assert err.status_code == 409
        assert err.detail["error"]["code"] == APIError.CONFLICT
        assert "already exists" in err.detail["error"]["message"]

    def test_rate_limited_error(self):
        err = rate_limited_error()
        assert err.status_code == 429
        assert err.detail["error"]["code"] == APIError.RATE_LIMITED

    def test_rate_limited_error_retry_after_header(self):
        err = rate_limited_error(retry_after=30)
        assert err.headers.get("Retry-After") == "30"

    def test_missing_tenant_error(self):
        err = missing_tenant_error()
        assert err.status_code == 400
        assert err.detail["error"]["code"] == APIError.MISSING_TENANT

    def test_tenant_access_denied_error_no_gym_id(self):
        err = tenant_access_denied_error()
        assert err.status_code == 403
        assert err.detail["error"]["code"] == APIError.TENANT_ACCESS_DENIED
        assert "do not have access" in err.detail["error"]["message"].lower()

    def test_tenant_access_denied_error_with_gym_id(self):
        err = tenant_access_denied_error("gym_abc123")
        assert "gym_abc123" in err.detail["error"]["message"]

    def test_permission_denied_error(self):
        err = permission_denied_error("members", "write")
        assert err.status_code == 403
        assert err.detail["error"]["code"] == APIError.PERMISSION_DENIED
        assert "write" in err.detail["error"]["message"]
        assert "members" in err.detail["error"]["message"]


# ── Pagination edge cases ──


class TestPaginationEdgeCases:
    """Additional edge cases for cursor-based pagination utilities."""

    def test_decode_cursor_invalid_base64(self):
        """Invalid cursor should raise (ValueError/KeyError) or return gracefully."""
        # The paginate_query function catches decode errors internally.
        items = [{"id": str(i)} for i in range(5)]
        paginated, pagination = paginate_query(items, limit=3, cursor="not-valid-base64!!!")
        # Should silently fall back to first page
        assert len(paginated) == 3
        assert pagination.has_previous_page is False

    def test_decode_cursor_missing_id_key(self):
        """Cursor JSON without 'id' should be handled gracefully."""
        import base64, json
        cursor = base64.urlsafe_b64encode(json.dumps({"other": "value"}).encode()).decode().rstrip("=")
        items = [{"id": str(i)} for i in range(5)]
        paginated, pagination = paginate_query(items, limit=3, cursor=cursor)
        # Falls back to first page since cursor_id won't match anything
        assert len(paginated) == 3

    def test_paginate_exact_page_boundary(self):
        """When items exactly fill the page, has_next_page should be False."""
        items = [{"id": str(i)} for i in range(3)]
        paginated, pagination = paginate_query(items, limit=3)
        assert len(paginated) == 3
        assert pagination.has_next_page is False

    def test_paginate_single_item(self):
        items = [{"id": "only"}]
        paginated, pagination = paginate_query(items, limit=10)
        assert len(paginated) == 1
        assert pagination.has_next_page is False
        assert pagination.cursor is None

    def test_paginate_object_with_attribute(self):
        """paginate_query should work with objects using getattr() for sort key."""
        class Item:
            def __init__(self, id_):
                self.id = id_

        items = [Item(str(i)) for i in range(5)]
        paginated, pagination = paginate_query(items, limit=2)
        assert len(paginated) == 2
        assert pagination.has_next_page is True
        assert pagination.cursor is not None

    def test_cursor_encodes_and_decodes_special_characters(self):
        """Cursors with ids that contain URL-unsafe chars should survive round-trip."""
        original_id = "usr_abc+def/xyz="
        encoded = encode_cursor(original_id)
        decoded = decode_cursor(encoded)
        assert decoded["id"] == original_id


# ── Premium helper functions ──


class TestPremiumHelpers:
    """Unit tests for internal helpers in app.routers.premium."""

    def test_estimate_1rm_normal(self):
        """Epley formula: weight * (1 + reps/30)."""
        result = _estimate_1rm(100.0, 10)
        assert abs(result - 100.0 * (1 + 10 / 30)) < 0.001

    def test_estimate_1rm_zero_reps_returns_weight(self):
        """Zero reps — weight is its own 1RM."""
        assert _estimate_1rm(80.0, 0) == 80.0

    def test_estimate_1rm_negative_reps_returns_weight(self):
        """Negative reps are treated same as zero — clamp to weight."""
        assert _estimate_1rm(80.0, -5) == 80.0

    def test_estimate_1rm_one_rep(self):
        result = _estimate_1rm(100.0, 1)
        assert abs(result - 100.0 * (1 + 1 / 30)) < 0.001

    def test_parse_ms_epoch_none(self):
        assert _parse_ms_epoch(None) is None

    def test_parse_ms_epoch_valid(self):
        # Unix epoch 0 = 1970-01-01 00:00:00 UTC
        result = _parse_ms_epoch(0)
        assert result is not None
        assert result == datetime(1970, 1, 1, 0, 0, 0)

    def test_parse_ms_epoch_string_value(self):
        """Accepts string that can be cast to int."""
        result = _parse_ms_epoch("1000000000000")  # year ~2001
        assert result is not None

    def test_parse_ms_epoch_invalid_string(self):
        assert _parse_ms_epoch("not-a-number") is None

    def test_parse_ms_epoch_non_numeric_type(self):
        assert _parse_ms_epoch(object()) is None

    def test_period_start_30d(self):
        before = datetime.now(timezone.utc).replace(tzinfo=None)
        result = _period_start("30d")
        after = datetime.now(timezone.utc).replace(tzinfo=None)
        # Should be approximately 30 days ago
        from datetime import timedelta
        expected_low = before - timedelta(days=30, seconds=1)
        expected_high = after - timedelta(days=30) + timedelta(seconds=1)
        assert expected_low <= result <= expected_high

    def test_period_start_90d(self):
        from datetime import timedelta
        result = _period_start("90d")
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        diff = now - result
        assert 89 < diff.days < 91

    def test_period_start_1y(self):
        from datetime import timedelta
        result = _period_start("1y")
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        diff = now - result
        assert 364 < diff.days < 366

    def test_period_start_unknown_returns_ancient_date(self):
        result = _period_start("unknown")
        assert result.year == 2000
