# Skill: pytest Test (Codex)

## Purpose
Generate pytest tests for IronLog API endpoints and business logic.

## Setup Pattern

```python
# tests/test_[domain].py
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_get_resource_success(
    client: AsyncClient,
    auth_headers: dict,
    test_gym_id: int,
):
    """Should return resource for authenticated user."""
    response = await client.get(
        "/api/v1/resources/1",
        headers=auth_headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["gym_id"] == test_gym_id


@pytest.mark.asyncio
async def test_get_resource_unauthenticated(client: AsyncClient):
    """Should return 401 for unauthenticated request."""
    response = await client.get("/api/v1/resources/1")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_tenant_isolation(
    client: AsyncClient,
    auth_headers_gym_a: dict,
    resource_from_gym_b: int,
):
    """Should NOT return resource from another gym."""
    response = await client.get(
        f"/api/v1/resources/{resource_from_gym_b}",
        headers=auth_headers_gym_a,
    )
    assert response.status_code == 404  # Not visible, not just forbidden
```

## Required Test Scenarios
For every new endpoint:
1. Success (200/201) with valid data
2. Unauthenticated (401)
3. Insufficient permissions (403)
4. Invalid input (422)
5. Tenant isolation — gym A cannot see gym B data
6. CSRF validation for write endpoints

## Validation
```bash
cd api && make test
cd api && make test-cov
```
