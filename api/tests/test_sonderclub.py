"""IronLog API — SonderClub white-label branding tests.

These tests verify that the SonderClub white-label seed correctly creates
the gym, admin user, and branding configuration, and that the branding
can be accessed via the public slug endpoint.
"""

from __future__ import annotations

import re

import pytest
from fastapi.testclient import TestClient

pytest.importorskip("sqlmodel")

from app.core.database import async_session_factory
from app.core.runtime_seeds import seed_sonderclub
from app.main import app
from app.models.gym import GymMembershipModel, GymModel
from app.models.user import UserModel
from app.models.whitelabel import GymBrandingModel


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


# ── Helpers ──

_HEX_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")


def _response_data(response):
    body = response.json()
    if isinstance(body, dict) and "data" in body:
        return body["data"]
    return body


async def _ensure_sonderclub():
    """Run the SonderClub seed and return result metadata."""
    return await seed_sonderclub()


# ── Seed unit tests ──


@pytest.mark.asyncio
async def test_sonderclub_seed_is_idempotent():
    """Running the seed twice must not raise and must produce the same slug."""
    result1 = await seed_sonderclub()
    result2 = await seed_sonderclub()
    assert result1["gym_slug"] == result2["gym_slug"]
    assert result1["admin_email"] == result2["admin_email"]


@pytest.mark.asyncio
async def test_sonderclub_gym_created():
    """The SonderClub gym row must exist after seeding."""
    await seed_sonderclub()
    async with async_session_factory() as session:
        from sqlalchemy import select

        result = await session.execute(
            select(GymModel).where(GymModel.slug == "sonderclub")
        )
        gym = result.scalar_one_or_none()
        assert gym is not None
        assert gym.name == "SonderClub"
        assert gym.slug == "sonderclub"


@pytest.mark.asyncio
async def test_sonderclub_admin_user_created():
    """The SonderClub admin user must exist after seeding."""
    await seed_sonderclub()
    async with async_session_factory() as session:
        from sqlalchemy import select

        result = await session.execute(
            select(UserModel).where(UserModel.email == "admin@sonderclub.com")
        )
        user = result.scalar_one_or_none()
        assert user is not None
        assert user.name == "Admin SonderClub"


@pytest.mark.asyncio
async def test_sonderclub_owner_membership_created():
    """The SonderClub admin must have an owner membership to the SonderClub gym."""
    await seed_sonderclub()
    async with async_session_factory() as session:
        from sqlalchemy import select

        gym_result = await session.execute(
            select(GymModel).where(GymModel.slug == "sonderclub")
        )
        gym = gym_result.scalar_one_or_none()
        assert gym is not None

        user_result = await session.execute(
            select(UserModel).where(UserModel.email == "admin@sonderclub.com")
        )
        user = user_result.scalar_one_or_none()
        assert user is not None

        membership_result = await session.execute(
            select(GymMembershipModel).where(
                GymMembershipModel.gym_id == gym.id,
                GymMembershipModel.user_id == user.id,
                GymMembershipModel.role == "owner",
            )
        )
        membership = membership_result.scalar_one_or_none()
        assert membership is not None
        assert membership.is_active is True


@pytest.mark.asyncio
async def test_sonderclub_branding_created():
    """The SonderClub GymBrandingModel entry must exist with correct fields."""
    await seed_sonderclub()
    async with async_session_factory() as session:
        from sqlalchemy import select

        result = await session.execute(
            select(GymBrandingModel).where(GymBrandingModel.gym_slug == "sonderclub")
        )
        branding = result.scalar_one_or_none()
        assert branding is not None
        assert branding.gym_name == "SonderClub"
        assert branding.app_name == "SonderClub Training"
        assert branding.is_active is True


@pytest.mark.asyncio
async def test_sonderclub_branding_colors_are_valid_hex():
    """SonderClub primary and secondary colors must be valid #RRGGBB values."""
    await seed_sonderclub()
    async with async_session_factory() as session:
        from sqlalchemy import select

        result = await session.execute(
            select(GymBrandingModel).where(GymBrandingModel.gym_slug == "sonderclub")
        )
        branding = result.scalar_one_or_none()
        assert branding is not None
        assert _HEX_RE.match(branding.primary_color_hex), (
            f"Invalid primary color: {branding.primary_color_hex}"
        )
        assert _HEX_RE.match(branding.secondary_color_hex), (
            f"Invalid secondary color: {branding.secondary_color_hex}"
        )


@pytest.mark.asyncio
async def test_sonderclub_branding_has_onboarding_message():
    """SonderClub branding must include a non-empty onboarding message."""
    await seed_sonderclub()
    async with async_session_factory() as session:
        from sqlalchemy import select

        result = await session.execute(
            select(GymBrandingModel).where(GymBrandingModel.gym_slug == "sonderclub")
        )
        branding = result.scalar_one_or_none()
        assert branding is not None
        assert branding.onboarding_message
        assert len(branding.onboarding_message) > 10


# ── HTTP endpoint tests ──


def test_sonderclub_branding_accessible_by_slug(client: TestClient):
    """GET /api/v1/whitelabel/config/sonderclub must return SonderClub branding."""
    import asyncio

    asyncio.get_event_loop().run_until_complete(seed_sonderclub())

    response = client.get("/api/v1/whitelabel/config/sonderclub")
    assert response.status_code == 200
    data = _response_data(response)
    assert data["gym_slug"] == "sonderclub"
    assert data["gym_name"] == "SonderClub"
    assert data["app_name"] == "SonderClub Training"


def test_sonderclub_branding_colors_valid_via_api(client: TestClient):
    """Branding colors returned via API must be valid hex values."""
    import asyncio

    asyncio.get_event_loop().run_until_complete(seed_sonderclub())

    response = client.get("/api/v1/whitelabel/config/sonderclub")
    assert response.status_code == 200
    data = _response_data(response)
    assert _HEX_RE.match(data["primary_color_hex"])
    assert _HEX_RE.match(data["secondary_color_hex"])


def test_unknown_gym_slug_returns_404(client: TestClient):
    """Requesting branding for an unknown slug must return 404."""
    response = client.get("/api/v1/whitelabel/config/totally-unknown-gym-xyz")
    assert response.status_code == 404
