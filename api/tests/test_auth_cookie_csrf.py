"""Focused tests for cookie auth + CSRF hardening."""

from __future__ import annotations

import uuid

import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import app


def _response_data(response):
    body = response.json()
    if isinstance(body, dict) and "data" in body:
        return body["data"]
    return body


def _csrf_headers(client: TestClient) -> dict[str, str]:
    csrf_token = client.cookies.get(settings.auth_cookie_csrf_name)
    assert csrf_token
    return {settings.auth_cookie_csrf_header: csrf_token}


def _register_and_login(client: TestClient) -> str:
    email = f"csrf-{uuid.uuid4().hex[:8]}@example.com"
    password = "securePassword123!"
    register = client.post(
        "/api/v1/auth/register",
        json={"name": "CSRF Test", "email": email, "password": password},
    )
    assert register.status_code in (200, 201)
    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert login.status_code == 200
    return email


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_login_sets_csrf_cookie(client: TestClient):
    _register_and_login(client)
    assert client.cookies.get(settings.auth_cookie_csrf_name)


def test_cookie_auth_mutation_requires_csrf_header(client: TestClient):
    _register_and_login(client)

    missing = client.patch("/api/v1/users/me", json={"name": "Blocked"})
    assert missing.status_code == 403

    allowed = client.patch(
        "/api/v1/users/me",
        headers=_csrf_headers(client),
        json={"name": "Allowed"},
    )
    assert allowed.status_code == 200


def test_refresh_cookie_requires_csrf_header(client: TestClient):
    _register_and_login(client)

    missing = client.post("/api/v1/auth/refresh")
    assert missing.status_code == 403

    allowed = client.post(
        "/api/v1/auth/refresh",
        headers=_csrf_headers(client),
    )
    assert allowed.status_code == 200
    payload = _response_data(allowed)
    assert payload.get("access_token")
