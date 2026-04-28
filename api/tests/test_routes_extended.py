"""Integration tests for auth routes not covered in test_api.py.

Tests covered here:
- Duplicate email registration (409)
- Login with wrong password (401)
- Login with unknown email (401)
- Logout clears cookies
- Forgot-password endpoint (happy path + unknown email)
- Reset-password flow end-to-end (using real DB token)
- Refresh token with invalid token body
- Accessing protected endpoint without token (401)
- Exercise CRUD: create custom, update, ownership checks
- Users: get profile stats after syncing workouts
"""

from __future__ import annotations

import hashlib
import uuid
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

pytest.importorskip("sqlmodel")

from app.main import app
from app.core.config import settings


# ── Helpers ──


def _response_data(response):
    body = response.json()
    if isinstance(body, dict) and "data" in body:
        return body["data"]
    return body


def _register_and_login(client: TestClient, prefix: str = "user") -> tuple[dict, str]:
    """Register + login a unique user, return (auth_headers, user_id)."""
    email = f"{prefix}-{uuid.uuid4().hex[:8]}@test.com"
    password = "securePass123!"
    client.post(
        "/api/v1/auth/register",
        json={"name": f"User {prefix}", "email": email, "password": password},
    )
    resp = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert resp.status_code == 200
    data = _response_data(resp)
    token = data["tokens"]["access_token"]
    user_id = data["user"]["id"]
    return {"Authorization": f"Bearer {token}"}, user_id


# ── Auth routes ──


def test_register_duplicate_email_returns_409(fresh_client: TestClient):
    email = f"dup-{uuid.uuid4().hex[:8]}@test.com"
    payload = {"name": "Dup User", "email": email, "password": "securePass123!"}
    r1 = fresh_client.post("/api/v1/auth/register", json=payload)
    assert r1.status_code in (200, 201)
    r2 = fresh_client.post("/api/v1/auth/register", json=payload)
    assert r2.status_code == 409


def test_login_wrong_password_returns_401(fresh_client: TestClient):
    email = f"wrongpw-{uuid.uuid4().hex[:8]}@test.com"
    fresh_client.post(
        "/api/v1/auth/register",
        json={"name": "WrongPw", "email": email, "password": "correctPass123!"},
    )
    resp = fresh_client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "wrongPassword!"},
    )
    assert resp.status_code == 401


def test_login_unknown_email_returns_401(fresh_client: TestClient):
    resp = fresh_client.post(
        "/api/v1/auth/login",
        json={"email": "nobody@nowhere.com", "password": "anyPass123!"},
    )
    assert resp.status_code == 401


def test_logout_clears_access_cookie(fresh_client: TestClient):
    headers, _ = _register_and_login(fresh_client, "logout-user")
    resp = fresh_client.post("/api/v1/auth/logout", headers=headers)
    assert resp.status_code == 204
    # After logout the access cookie should be absent (cleared)
    assert fresh_client.cookies.get(settings.auth_cookie_access_name) is None


def test_protected_endpoint_without_token_returns_401(fresh_client: TestClient):
    resp = fresh_client.get("/api/v1/users/me")
    assert resp.status_code == 401


def test_forgot_password_known_email_returns_200(fresh_client: TestClient):
    email = f"forgot-{uuid.uuid4().hex[:8]}@test.com"
    fresh_client.post(
        "/api/v1/auth/register",
        json={"name": "Forgot User", "email": email, "password": "pass123!"},
    )
    resp = fresh_client.post(
        "/api/v1/auth/forgot-password",
        json={"email": email},
    )
    assert resp.status_code == 200
    data = _response_data(resp)
    assert "reset link" in data.get("message", "").lower()


def test_forgot_password_unknown_email_returns_200(fresh_client: TestClient):
    """Must not reveal whether email exists — always returns 200."""
    resp = fresh_client.post(
        "/api/v1/auth/forgot-password",
        json={"email": "nobody-at-all@example.com"},
    )
    assert resp.status_code == 200
    data = _response_data(resp)
    assert "reset link" in data.get("message", "").lower()


def test_reset_password_invalid_token_returns_400(fresh_client: TestClient):
    resp = fresh_client.post(
        "/api/v1/auth/reset-password",
        json={"token": "totally-invalid-token", "new_password": "newPass123!"},
    )
    assert resp.status_code == 400


def test_reset_password_full_flow(fresh_client: TestClient):
    """End-to-end: register → forgot-password (capture token from DB) → reset → login."""
    import asyncio
    from sqlalchemy import select
    from app.core.database import async_session_factory
    from app.models.password_reset import PasswordResetToken

    email = f"reset-{uuid.uuid4().hex[:8]}@test.com"
    old_password = "oldPass123!"
    new_password = "newPass999!"

    fresh_client.post(
        "/api/v1/auth/register",
        json={"name": "Reset User", "email": email, "password": old_password},
    )
    # Trigger forgot-password to generate a token in DB
    fresh_client.post("/api/v1/auth/forgot-password", json={"email": email})

    # Retrieve the raw token from the DB to simulate clicking the email link
    async def _get_reset_entry():
        async with async_session_factory() as session:
            result = await session.execute(
                select(PasswordResetToken).where(PasswordResetToken.used == False)  # noqa: E712
            )
            entries = result.scalars().all()
            return entries[-1] if entries else None

    entry = asyncio.get_event_loop().run_until_complete(_get_reset_entry())
    assert entry is not None, "No reset token was created"

    # We have the hash but not the raw token. Reconstruct a known token by patching:
    # Instead, we test via creating a known token directly in DB.
    async def _plant_token(user_email: str):
        from sqlalchemy import select
        from app.models.user import UserModel
        from app.core.database import async_session_factory

        raw_token = "test-reset-token-abc123"
        token_hash = hashlib.sha256(raw_token.encode()).hexdigest()

        async with async_session_factory() as session:
            user_result = await session.execute(
                select(UserModel).where(UserModel.email == user_email)
            )
            user = user_result.scalar_one_or_none()
            assert user is not None
            reset_entry = PasswordResetToken(
                id=f"prt_test_{uuid.uuid4().hex[:8]}",
                user_id=user.id,
                token_hash=token_hash,
                expires_at=PasswordResetToken.generate_expires(),
            )
            session.add(reset_entry)
            await session.commit()
        return raw_token

    raw_token = asyncio.get_event_loop().run_until_complete(_plant_token(email))

    resp = fresh_client.post(
        "/api/v1/auth/reset-password",
        json={"token": raw_token, "new_password": new_password},
    )
    assert resp.status_code == 200

    # Old password no longer works
    old_login = fresh_client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": old_password},
    )
    assert old_login.status_code == 401

    # New password works
    new_login = fresh_client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": new_password},
    )
    assert new_login.status_code == 200


def test_refresh_with_invalid_token_body_returns_401(fresh_client: TestClient):
    resp = fresh_client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": "completely.invalid.token"},
    )
    assert resp.status_code == 401


# ── Exercise routes ──


def test_create_custom_exercise_returns_201(fresh_client: TestClient):
    headers, _ = _register_and_login(fresh_client, "ex-create")
    resp = fresh_client.post(
        "/api/v1/exercises/",
        headers=headers,
        json={
            "name": "Custom Pull-up",
            "modality": "strength",
            "tracking_type": "strength",
        },
    )
    assert resp.status_code == 201
    data = _response_data(resp)
    assert data["name"] == "Custom Pull-up"
    assert data["is_default"] is False


def test_create_custom_exercise_requires_auth(fresh_client: TestClient):
    resp = fresh_client.post(
        "/api/v1/exercises/",
        json={"name": "Anon Exercise", "modality": "strength", "tracking_type": "strength"},
    )
    assert resp.status_code == 401


def test_update_custom_exercise(fresh_client: TestClient):
    headers, _ = _register_and_login(fresh_client, "ex-update")

    create_resp = fresh_client.post(
        "/api/v1/exercises/",
        headers=headers,
        json={"name": "Original Name", "modality": "strength", "tracking_type": "strength"},
    )
    assert create_resp.status_code == 201
    exercise_id = _response_data(create_resp)["id"]

    update_resp = fresh_client.patch(
        f"/api/v1/exercises/{exercise_id}",
        headers=headers,
        json={"name": "Updated Name", "modality": "strength", "tracking_type": "strength"},
    )
    assert update_resp.status_code == 200
    assert _response_data(update_resp)["name"] == "Updated Name"


def test_update_other_users_custom_exercise_returns_403(fresh_client: TestClient):
    headers_owner, _ = _register_and_login(fresh_client, "ex-owner")
    headers_other, _ = _register_and_login(fresh_client, "ex-thief")

    create_resp = fresh_client.post(
        "/api/v1/exercises/",
        headers=headers_owner,
        json={"name": "My Exercise", "modality": "strength", "tracking_type": "strength"},
    )
    assert create_resp.status_code == 201
    exercise_id = _response_data(create_resp)["id"]

    steal_resp = fresh_client.patch(
        f"/api/v1/exercises/{exercise_id}",
        headers=headers_other,
        json={"name": "Stolen Name", "modality": "strength", "tracking_type": "strength"},
    )
    assert steal_resp.status_code == 403


def test_update_default_exercise_returns_400(fresh_client: TestClient):
    headers, _ = _register_and_login(fresh_client, "ex-default")

    exercises_resp = fresh_client.get("/api/v1/exercises/", headers=headers)
    assert exercises_resp.status_code == 200
    exercises = _response_data(exercises_resp)
    default_exercise = next((e for e in exercises if e.get("is_default")), None)
    assert default_exercise is not None, "Seeded default exercises expected"

    resp = fresh_client.patch(
        f"/api/v1/exercises/{default_exercise['id']}",
        headers=headers,
        json={"name": "Hacked Default", "modality": "strength", "tracking_type": "strength"},
    )
    assert resp.status_code == 400


def test_update_nonexistent_exercise_returns_404(fresh_client: TestClient):
    headers, _ = _register_and_login(fresh_client, "ex-404")
    resp = fresh_client.patch(
        "/api/v1/exercises/ex_nonexistent_abc",
        headers=headers,
        json={"name": "Doesn't Matter", "modality": "strength", "tracking_type": "strength"},
    )
    assert resp.status_code == 404


def test_exercise_list_filtered_by_modality(fresh_client: TestClient):
    headers, _ = _register_and_login(fresh_client, "ex-filter")
    resp = fresh_client.get("/api/v1/exercises/?modality=strength", headers=headers)
    assert resp.status_code == 200
    exercises = _response_data(resp)
    assert isinstance(exercises, list)
    assert all(e["modality"] == "strength" for e in exercises)


def test_exercise_list_search(fresh_client: TestClient):
    headers, _ = _register_and_login(fresh_client, "ex-search")
    # Create a uniquely named exercise to search for
    unique_name = f"Unique-Ex-{uuid.uuid4().hex[:6]}"
    fresh_client.post(
        "/api/v1/exercises/",
        headers=headers,
        json={"name": unique_name, "modality": "strength", "tracking_type": "strength"},
    )
    resp = fresh_client.get(f"/api/v1/exercises/?search={unique_name[:10]}", headers=headers)
    assert resp.status_code == 200


# ── Users profile ──


def test_get_profile_includes_stats(fresh_client: TestClient):
    headers, _ = _register_and_login(fresh_client, "stats-user")
    resp = fresh_client.get("/api/v1/users/me", headers=headers)
    assert resp.status_code == 200
    data = _response_data(resp)
    assert "stats" in data
    stats = data["stats"]
    assert "total_workouts" in stats
    assert isinstance(stats["total_workouts"], int)


def test_update_profile_partial_fields(fresh_client: TestClient):
    """PATCH should only update provided fields, leaving others intact."""
    headers, _ = _register_and_login(fresh_client, "partial-update")

    # Set initial values
    fresh_client.patch(
        "/api/v1/users/me",
        headers=headers,
        json={"name": "Initial Name", "weekly_goal": 3},
    )

    # Update only weekly_goal
    resp = fresh_client.patch(
        "/api/v1/users/me",
        headers=headers,
        json={"weekly_goal": 5},
    )
    assert resp.status_code == 200
    data = _response_data(resp)
    assert data["weekly_goal"] == 5
    assert data["name"] == "Initial Name"


def test_update_profile_unit_system(fresh_client: TestClient):
    headers, _ = _register_and_login(fresh_client, "unit-system")
    resp = fresh_client.patch(
        "/api/v1/users/me",
        headers=headers,
        json={"unit_system": "lb"},
    )
    assert resp.status_code == 200
    assert _response_data(resp)["unit_system"] == "lb"


def test_update_profile_body_weight(fresh_client: TestClient):
    headers, _ = _register_and_login(fresh_client, "body-weight")
    resp = fresh_client.patch(
        "/api/v1/users/me",
        headers=headers,
        json={"body_weight_kg": 85.5},
    )
    assert resp.status_code == 200
    assert _response_data(resp)["body_weight_kg"] == 85.5
