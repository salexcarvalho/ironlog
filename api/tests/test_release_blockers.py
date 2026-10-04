"""IronLog API — Testes dos bloqueadores de release descritos em SPECS.md §4.7.

A spec nomeia três condições que impedem o release:

1. qualquer violação de isolamento tenant  → marker ``tenant`` (test_tenant_isolation.py)
2. endpoint de gestão sem verificação de permissão → marker ``rbac`` (aqui)
3. fluxo LGPD sem audit trail → marker ``lgpd`` (aqui)

Este arquivo cobre (2) e (3), mais o contrato de erro do API_PLAN (``contract``) e o
caminho offline-first de sync (``sync``), que não tinham nenhuma cobertura.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

pytest.importorskip("sqlmodel")

from conftest import run_async

from app.core.database import async_session_factory
from app.main import app
from app.models.gym import GymMembershipModel


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


# ── Helpers ──


def _data(response):
    body = response.json()
    return body["data"] if isinstance(body, dict) and "data" in body else body


def _register(client: TestClient, prefix: str) -> tuple[dict[str, str], str]:
    """Register a fresh user and return (auth headers, user id)."""
    email = f"{prefix.lower()}-{uuid.uuid4().hex[:8]}@example.com"
    response = client.post(
        "/api/v1/auth/register",
        json={"name": prefix, "email": email, "password": "securePassword123!"},
    )
    assert response.status_code in (200, 201), response.text
    payload = _data(response)
    return {"Authorization": f"Bearer {payload['tokens']['access_token']}"}, payload["user"]["id"]


def _create_gym(client: TestClient, prefix: str) -> tuple[dict[str, str], str, str]:
    """Create a gym; the creator becomes owner. Returns (headers, gym_id, user_id)."""
    headers, user_id = _register(client, prefix)
    response = client.post(
        "/api/v1/management/gyms",
        headers=headers,
        params={"name": f"Gym {prefix}", "slug": f"{prefix.lower()}-{uuid.uuid4().hex[:8]}"},
    )
    assert response.status_code == 200, response.text
    gym_id = _data(response)["id"]
    return {**headers, "X-Gym-Id": gym_id}, gym_id, user_id


def _add_member(user_id: str, gym_id: str, role: str) -> None:
    """Attach ``user_id`` to ``gym_id`` with ``role``."""

    async def _run():
        async with async_session_factory() as session:
            await session.merge(
                GymMembershipModel(
                    id=f"gm_{gym_id}_{user_id}",
                    user_id=user_id,
                    gym_id=gym_id,
                    role=role,
                )
            )
            await session.commit()

    run_async(_run())


def _error(response) -> dict:
    body = response.json()
    assert "error" in body, f"resposta sem envelope de erro: {body}"
    return body["error"]


# ── RBAC: SPECS.md §4.7 "endpoint de gestão sem verificação de permissão" ──


@pytest.mark.rbac
def test_staff_cannot_write_where_owner_can(client: TestClient):
    """O papel `staff` só tem `read` no seed; escrita deve ser negada com 403.

    Cobre o bloqueador de release "endpoint de gestão sem verificação de
    permissão": o mesmo endpoint é exercido pelos dois papéis, então o teste
    falha tanto se a permissão sumir quanto se ela passar a barrar o owner.
    """
    owner_headers, gym_id, _ = _create_gym(client, "RbacOwner")
    staff_headers, staff_id = _register(client, "RbacStaff")
    _add_member(staff_id, gym_id, "staff")
    staff_headers = {**staff_headers, "X-Gym-Id": gym_id}

    payload = {"name": f"Grupo {uuid.uuid4().hex[:6]}"}

    denied = client.post("/api/v1/management/muscle-groups", headers=staff_headers, json=payload)
    assert denied.status_code == 403, denied.text
    assert _error(denied)["code"] == "PERMISSION_DENIED"

    allowed = client.post("/api/v1/management/muscle-groups", headers=owner_headers, json=payload)
    assert allowed.status_code in (200, 201), allowed.text


@pytest.mark.rbac
def test_staff_keeps_read_access(client: TestClient):
    """`staff` tem `read` no seed — negar leitura seria regressão na direção oposta."""
    _, gym_id, _ = _create_gym(client, "RbacRead")
    staff_headers, staff_id = _register(client, "RbacReader")
    _add_member(staff_id, gym_id, "staff")

    response = client.get(
        "/api/v1/management/overview",
        headers={**staff_headers, "X-Gym-Id": gym_id},
    )
    assert response.status_code == 200, response.text


@pytest.mark.rbac
def test_permissions_me_reports_role_capabilities(client: TestClient):
    """O dashboard monta o menu a partir daqui; o papel precisa vir junto."""
    owner_headers, _, _ = _create_gym(client, "RbacMe")
    response = client.get("/api/v1/management/permissions/me", headers=owner_headers)
    assert response.status_code == 200, response.text
    data = _data(response)
    assert data["role"] == "owner"
    assert data["permissions"]


# ── LGPD: SPECS.md §4.7 "fluxo LGPD sem audit trail" ──


@pytest.mark.lgpd
def test_privacy_request_lifecycle_is_audited(client: TestClient):
    """Criar e processar uma requisição LGPD tem de deixar rastro em audit-logs.

    Este é o bloqueador "fluxo LGPD sem audit trail" (FR-096): o teste falha se
    o endpoint de processamento parar de gravar auditoria, mesmo continuando a
    responder 200.
    """
    owner_headers, gym_id, _ = _create_gym(client, "LgpdOwner")

    created = client.post(
        "/api/v1/privacy/requests",
        headers=owner_headers,
        json={"request_type": "access", "details": "Titular pediu cópia dos dados."},
    )
    assert created.status_code in (200, 201), created.text
    request_id = _data(created)["id"]

    listed = client.get("/api/v1/privacy/requests", headers=owner_headers)
    assert listed.status_code == 200, listed.text
    assert any(item["id"] == request_id for item in _data(listed)["requests"])

    processed = client.post(
        f"/api/v1/privacy/requests/{request_id}/process",
        headers=owner_headers,
        json={"action": "completed"},
    )
    assert processed.status_code == 200, processed.text

    logs = client.get("/api/v1/privacy/audit-logs", headers=owner_headers)
    assert logs.status_code == 200, logs.text
    entries = _data(logs)["logs"]
    assert entries, "nenhuma entrada de auditoria gravada para o fluxo LGPD"
    trail = [(e["resource_type"], e["action"], e["resource_id"]) for e in entries if e["resource_id"] == request_id]
    assert ("privacy_request", "process_completed", request_id) in trail, trail


@pytest.mark.lgpd
def test_privacy_request_rejects_unknown_type(client: TestClient):
    """Só os cinco tipos da LGPD previstos no modelo são aceitos."""
    owner_headers, _, _ = _create_gym(client, "LgpdType")
    response = client.post(
        "/api/v1/privacy/requests",
        headers=owner_headers,
        json={"request_type": "telepatia", "details": "tipo inexistente"},
    )
    assert response.status_code == 400, response.text


# ── Contrato de erro: API_PLAN.md ──


@pytest.mark.contract
def test_error_envelope_exposes_code_at_top_level(client: TestClient):
    """Erros seguem {"success": false, "error": {"code", "message"}}.

    Regressão histórica: o handler padrão do FastAPI aninhava o payload sob
    `detail`, e o middleware de envelope embrulhava de novo, escondendo o código
    em `data.detail`. Nem dashboard nem app conseguiam ramificar por código.
    """
    client.cookies.clear()
    response = client.get("/api/v1/management/overview")
    assert response.status_code == 401
    body = response.json()
    assert body["success"] is False
    error = _error(response)
    assert error["code"] == "AUTH_REQUIRED"
    assert error["message"]
    assert "requestId" in error and "timestamp" in error


@pytest.mark.contract
def test_validation_error_lists_offending_fields(client: TestClient):
    """422 traz VALIDATION_ERROR com o detalhamento por campo."""
    response = client.post("/api/v1/auth/register", json={"email": "sem-arroba"})
    assert response.status_code == 422
    error = _error(response)
    assert error["code"] == "VALIDATION_ERROR"
    assert isinstance(error["details"], list) and error["details"]
    assert all("field" in item for item in error["details"])


@pytest.mark.contract
def test_missing_tenant_header_has_its_own_code(client: TestClient):
    """400 MISSING_TENANT distingue "faltou header" de "sem acesso" (403)."""
    headers, _ = _register(client, "ContractTenant")
    response = client.get("/api/v1/management/overview", headers=headers)
    assert response.status_code == 400, response.text
    assert _error(response)["code"] == "MISSING_TENANT"


@pytest.mark.contract
def test_success_envelope_is_untouched(client: TestClient):
    """O handler de erro não pode alterar respostas de sucesso."""
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert set(body) == {"success", "data", "meta"}


# ── Sync: caminho offline-first ──


def _push_session(client: TestClient, headers: dict[str, str], *, volume: float = 4200.0) -> str:
    session_id = f"ws_{uuid.uuid4().hex[:12]}"
    now = datetime.now(UTC).isoformat()
    response = client.post(
        "/api/v1/sync/push",
        headers=headers,
        json={
            "operations": [
                {
                    "type": "create",
                    "entity": "workout_session",
                    "id": session_id,
                    "local_timestamp": now,
                    "data": {
                        "id": session_id,
                        "name": "Treino Sync",
                        "started_at": now,
                        "duration_minutes": 55,
                        "total_volume_kg": volume,
                        "exercises": [],
                    },
                }
            ],
            "last_sync_at": None,
        },
    )
    assert response.status_code == 200, response.text
    return session_id


@pytest.mark.sync
def test_push_then_pull_round_trip(client: TestClient):
    """O que o cliente empurra tem de voltar no pull — base do offline-first."""
    headers, _ = _register(client, "SyncRoundTrip")
    session_id = _push_session(client, headers)

    pushed = _data(
        client.post(
            "/api/v1/sync/push",
            headers=headers,
            json={"operations": [], "last_sync_at": None},
        )
    )
    assert "synced" in pushed

    pulled = client.get("/api/v1/sync/pull", headers=headers)
    assert pulled.status_code == 200, pulled.text
    payload = _data(pulled)
    sessions = payload.get("workout_sessions", [])
    assert any(item["id"] == session_id for item in sessions), payload


@pytest.mark.sync
def test_push_is_idempotent_for_same_id(client: TestClient):
    """Reenvio da mesma operação (retry de rede) não pode duplicar a sessão."""
    headers, _ = _register(client, "SyncIdempotent")
    session_id = f"ws_{uuid.uuid4().hex[:12]}"
    now = datetime.now(UTC).isoformat()
    operation = {
        "type": "create",
        "entity": "workout_session",
        "id": session_id,
        "local_timestamp": now,
        "data": {
            "id": session_id,
            "name": "Treino Repetido",
            "started_at": now,
            "duration_minutes": 40,
            "total_volume_kg": 3000.0,
            "exercises": [],
        },
    }
    body = {"operations": [operation], "last_sync_at": None}

    assert client.post("/api/v1/sync/push", headers=headers, json=body).status_code == 200
    assert client.post("/api/v1/sync/push", headers=headers, json=body).status_code == 200

    pulled = _data(client.get("/api/v1/sync/pull", headers=headers))
    matches = [s for s in pulled.get("workout_sessions", []) if s["id"] == session_id]
    assert len(matches) == 1, f"push duplicou a sessão: {matches}"


@pytest.mark.sync
def test_sync_requires_authentication(client: TestClient):
    """Sync carrega dados de treino do usuário; nunca pode ser anônimo."""
    client.cookies.clear()
    response = client.post("/api/v1/sync/push", json={"operations": [], "last_sync_at": None})
    assert response.status_code in (401, 403), response.text


@pytest.mark.sync
def test_sync_endpoints_expose_rate_limit_headers(client: TestClient):
    """Regressão: slowapi lançava 500 nos endpoints decorados que retornam dict.

    Os endpoints de sync e admin não declaravam ``response: Response``, então a
    injeção de headers de rate limit estourava. Um 200 com o header presente
    prova que o caminho de injeção roda inteiro.
    """
    headers, _ = _register(client, "SyncHeaders")
    response = client.post(
        "/api/v1/sync/push",
        headers=headers,
        json={"operations": [], "last_sync_at": None},
    )
    assert response.status_code == 200, response.text
    assert any(h.lower().startswith("x-ratelimit") for h in response.headers), dict(response.headers)


@pytest.mark.smoke
def test_health_endpoint_reports_database(client: TestClient):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert _data(response)["status"] in ("ok", "healthy", "degraded")
