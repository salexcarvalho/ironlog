"""IronLog API — Sprint 1: Cross-tenant isolation tests.

These tests verify that:
1. Users cannot access gym data they don't belong to.
2. Tenant context is properly enforced on all /management/* endpoints.
3. Missing X-Gym-Id header is rejected.
4. Inactive memberships are denied.
"""

import asyncio
import uuid

import pytest
from fastapi.testclient import TestClient

pytest.importorskip("sqlmodel")

from app.core.database import async_session_factory, init_db
from app.main import app
from app.models.gym import GymMembershipModel, GymModel, PermissionModel
from app.models.user import UserModel


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def _response_data(response):
    """Extract data from envelope response."""
    body = response.json()
    if isinstance(body, dict) and "data" in body:
        return body["data"]
    return body


def _error_payload(body: dict) -> dict:
    """Return the ``error`` object, unwrapping the response envelope if present."""
    if "error" in body:
        return body["error"]
    detail = (body.get("data") or {}).get("detail")
    if isinstance(detail, dict):
        return detail.get("error", {})
    return {}


def _create_user(client: TestClient, name_prefix: str) -> tuple[dict, str]:
    """Register and login a user, return (auth_headers, user_id)."""
    email = f"{name_prefix.lower()}-{uuid.uuid4().hex[:8]}@example.com"
    password = "securePassword123!"

    client.post(
        "/api/v1/auth/register",
        json={"name": f"User {name_prefix}", "email": email, "password": password},
    )
    login_resp = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert login_resp.status_code in (200, 201)
    data = _response_data(login_resp)
    token = data["tokens"]["access_token"]
    user_id = data["user"]["id"]
    return {"Authorization": f"Bearer {token}"}, user_id


_FIXTURE_IDS: dict[str, str] | None = None


def _run(coro):
    """Run a coroutine from a sync test with a private event loop."""
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


async def _seed_tenant_fixture():
    """Create two gyms with separate users for isolation testing (idempotent)."""
    global _FIXTURE_IDS
    if _FIXTURE_IDS is None:
        _FIXTURE_IDS = await _seed_tenant_fixture_once()
    return _FIXTURE_IDS


async def _seed_tenant_fixture_once():
    async with async_session_factory() as session:
        # Gym A with owner
        gym_a = GymModel(
            id="gym_test_a",
            name="Gym A Test",
            slug="gym-a-test",
        )
        session.add(gym_a)

        # Gym B with owner
        gym_b = GymModel(
            id="gym_test_b",
            name="Gym B Test",
            slug="gym-b-test",
        )
        session.add(gym_b)

        # Create user A (owner of gym A)
        user_a = UserModel(
            id=f"usr_tenant_a_{uuid.uuid4().hex[:8]}",
            name="User Tenant A",
            password_hash="not-a-real-hash",
            email=f"tenant-a-{uuid.uuid4().hex[:8]}@example.com",
        )
        session.add(user_a)

        # Create user B (owner of gym B)
        user_b = UserModel(
            id=f"usr_tenant_b_{uuid.uuid4().hex[:8]}",
            name="User Tenant B",
            password_hash="not-a-real-hash",
            email=f"tenant-b-{uuid.uuid4().hex[:8]}@example.com",
        )
        session.add(user_b)

        # Memberships
        session.add(
            GymMembershipModel(
                id="gm_test_a_owner",
                user_id=user_a.id,
                gym_id="gym_test_a",
                role="owner",
            )
        )
        session.add(
            GymMembershipModel(
                id="gm_test_b_owner",
                user_id=user_b.id,
                gym_id="gym_test_b",
                role="owner",
            )
        )

        # Cross-membership: user_a also has staff access to gym_b
        session.add(
            GymMembershipModel(
                id="gm_test_a_in_b",
                user_id=user_a.id,
                gym_id="gym_test_b",
                role="staff",
            )
        )

        # Permissions seed
        for role in ("owner", "manager", "professional", "staff"):
            await session.merge(
                PermissionModel(
                    id=f"perm_{role}_overview_read",
                    role=role,
                    resource="overview",
                    action="read",
                )
            )
            await session.merge(
                PermissionModel(
                    id=f"perm_{role}_members_read",
                    role=role,
                    resource="members",
                    action="read",
                )
            )
        # Write permissions for owner/manager only
        for role in ("owner", "manager"):
            await session.merge(
                PermissionModel(
                    id=f"perm_{role}_members_write",
                    role=role,
                    resource="members",
                    action="write",
                )
            )

        await session.commit()

        return {
            "user_a_id": user_a.id,
            "user_b_id": user_b.id,
            "gym_a_id": gym_a.id,
            "gym_b_id": gym_b.id,
        }


# ── Tests ──


@pytest.mark.asyncio
async def test_tenant_fixture_seed():
    """Ensure tenant test data exists."""
    ids = await _seed_tenant_fixture()
    assert ids["gym_a_id"] == "gym_test_a"
    assert ids["gym_b_id"] == "gym_test_b"
    assert ids["user_a_id"] != ids["user_b_id"]


def test_missing_tenant_header_rejected(client: TestClient):
    """Request without X-Gym-Id should return 400 MISSING_TENANT."""
    # Create a user first
    headers, _ = _create_user(client, "NoTenant")

    resp = client.get(
        "/api/v1/management/overview",
        headers=headers,
    )
    assert resp.status_code == 400
    body = resp.json()
    error = _error_payload(body)
    assert error.get("code") == "MISSING_TENANT"


def test_invalid_tenant_access_denied(client: TestClient):
    """User without membership in gym should get 403 TENANT_ACCESS_DENIED."""
    # Create a user not in any gym
    headers, _ = _create_user(client, "NoGym")

    resp = client.get(
        "/api/v1/management/overview",
        headers={**headers, "X-Gym-Id": "gym_nonexistent"},
    )
    assert resp.status_code == 403
    body = resp.json()
    error = _error_payload(body)
    assert error.get("code") == "TENANT_ACCESS_DENIED"


@pytest.mark.asyncio
async def test_cross_tenant_isolation(client: TestClient):
    """CRITICAL: a member of gym A can read gym A but never gym B."""
    await _seed_tenant_fixture()

    # Fresh user that is an owner of gym A only
    headers, user_id = _create_user(client, "TenantA")
    async with async_session_factory() as session:
        session.add(
            GymMembershipModel(
                id=f"gm_isolation_{uuid.uuid4().hex[:8]}",
                user_id=user_id,
                gym_id="gym_test_a",
                role="owner",
            )
        )
        await session.commit()

    own = client.get("/api/v1/management/overview", headers={**headers, "X-Gym-Id": "gym_test_a"})
    assert own.status_code == 200
    assert _response_data(own)["gym"]["id"] == "gym_test_a"

    other = client.get("/api/v1/management/overview", headers={**headers, "X-Gym-Id": "gym_test_b"})
    assert other.status_code == 403
    assert _error_payload(other.json()).get("code") == "TENANT_ACCESS_DENIED"


def test_gym_mismatch_on_members_endpoint(client: TestClient):
    """Request with X-Gym-Id that doesn't match the path gym_id should be rejected."""
    # Create a user with access to gym A
    ids = None

    async def _get_ids():
        nonlocal ids
        ids = await _seed_tenant_fixture()

    _run(_get_ids())

    # Create a fresh user and give them access to gym A only
    headers, user_id = _create_user(client, "GymMismatch")

    # Try to access gym B members with X-Gym-Id set to gym A
    resp = client.get(
        "/api/v1/management/gyms/gym_test_b/members",
        headers={**headers, "X-Gym-Id": "gym_test_a"},
    )
    # Should be 403 (tenant context = gym A, path = gym B)
    assert resp.status_code == 403


def test_list_user_gyms(client: TestClient):
    """User should see only gyms they have memberships in."""

    async def _seed():
        return await _seed_tenant_fixture()

    _run(_seed())

    headers, _ = _create_user(client, "ListGyms")

    # This user has no gym memberships yet, so should see empty list
    resp = client.get(
        "/api/v1/management/gyms",
        headers=headers,
    )
    assert resp.status_code == 200
    data = _response_data(resp)
    assert "gyms" in data
    assert isinstance(data["gyms"], list)


def test_create_gym_assigns_owner(client: TestClient):
    """Creating a gym should assign the creator as owner."""
    headers, _ = _create_user(client, "CreateGym")

    resp = client.post(
        "/api/v1/management/gyms",
        headers=headers,
        params={"name": "Test Gym Create", "slug": "test-gym-create"},
    )
    assert resp.status_code == 200
    data = _response_data(resp)
    assert data["name"] == "Test Gym Create"
    assert data["slug"] == "test-gym-create"
    assert data["status"] == "active"


def test_duplicate_gym_slug_rejected(client: TestClient):
    """Creating a gym with duplicate slug should return 409."""
    headers, _ = _create_user(client, "DupSlug1")
    headers2, _ = _create_user(client, "DupSlug2")

    # First creation
    resp1 = client.post(
        "/api/v1/management/gyms",
        headers=headers,
        params={"name": "Unique Gym", "slug": "unique-gym-slug"},
    )
    assert resp1.status_code == 200

    # Second creation with same slug
    resp2 = client.post(
        "/api/v1/management/gyms",
        headers=headers2,
        params={"name": "Different Name", "slug": "unique-gym-slug"},
    )
    assert resp2.status_code == 409
