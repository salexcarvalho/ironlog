"""IronLog API — MCP (Model Context Protocol) server tests.

These tests verify that the MCP endpoint correctly implements the JSON-RPC 2.0
protocol for the initialize, tools/list, and tools/call methods.

O endpoint exige autenticação desde que se descobriu que `ironlog_get_workout_summary`
servia o histórico agregado de qualquer usuário para um POST anônimo — ver
`tests/test_mcp_auth.py`. Estes testes, que eram anônimos, passaram a apresentar
credencial; o protocolo em si não mudou.
"""

from __future__ import annotations

import uuid

import pytest
from fastapi.testclient import TestClient

pytest.importorskip("sqlmodel")

from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


_CREDENCIAL: dict[str, str] = {}


def _headers(client: TestClient) -> dict[str, str]:
    """Registra um usuário uma vez e reaproveita o token no módulo."""
    if not _CREDENCIAL:
        email = f"mcp-{uuid.uuid4().hex[:8]}@example.com"
        resposta = client.post(
            "/api/v1/auth/register",
            json={"name": "MCP", "email": email, "password": "securePassword123!"},
        )
        assert resposta.status_code in (200, 201), resposta.text
        body = resposta.json()
        dados = body.get("data", body)
        _CREDENCIAL["Authorization"] = f"Bearer {dados['tokens']['access_token']}"
    return dict(_CREDENCIAL)


def _mcp(client: TestClient, method: str, params: dict | None = None, req_id: int = 1) -> dict:
    """Send a JSON-RPC 2.0 request to the MCP endpoint and unwrap the response envelope."""
    payload: dict = {"jsonrpc": "2.0", "method": method, "id": req_id}
    if params is not None:
        payload["params"] = params
    response = client.post("/api/v1/mcp", json=payload, headers=_headers(client))
    assert response.status_code == 200
    body = response.json()
    # Unwrap ResponseEnvelopeMiddleware envelope: {success, data, meta}
    if isinstance(body, dict) and "data" in body:
        return body["data"]
    return body


class TestMCPInitialize:
    """Tests for the MCP initialize handshake."""

    def test_initialize_returns_server_info(self, client: TestClient):
        body = _mcp(client, "initialize", {})
        assert "result" in body
        result = body["result"]
        assert result["serverInfo"]["name"] == "ironlog-mcp"
        assert "protocolVersion" in result

    def test_initialize_reports_tools_capability(self, client: TestClient):
        body = _mcp(client, "initialize", {})
        caps = body["result"]["capabilities"]
        assert "tools" in caps

    def test_initialize_echoes_request_id(self, client: TestClient):
        body = _mcp(client, "initialize", {}, req_id=42)
        assert body["id"] == 42


class TestMCPToolsList:
    """Tests for the tools/list method."""

    def test_tools_list_returns_list(self, client: TestClient):
        body = _mcp(client, "tools/list")
        assert "result" in body
        tools = body["result"]["tools"]
        assert isinstance(tools, list)
        assert len(tools) >= 4

    def test_tools_list_includes_required_tools(self, client: TestClient):
        body = _mcp(client, "tools/list")
        names = {t["name"] for t in body["result"]["tools"]}
        assert "ironlog_list_muscle_groups" in names
        assert "ironlog_search_exercises" in names
        assert "ironlog_get_exercise" in names
        assert "ironlog_get_workout_summary" in names

    def test_each_tool_has_schema(self, client: TestClient):
        body = _mcp(client, "tools/list")
        for tool in body["result"]["tools"]:
            assert "name" in tool
            assert "description" in tool
            assert "inputSchema" in tool


class TestMCPCallListMuscleGroups:
    """Tests for the ironlog_list_muscle_groups tool."""

    def test_list_muscle_groups_returns_content(self, client: TestClient):
        body = _mcp(
            client,
            "tools/call",
            {"name": "ironlog_list_muscle_groups", "arguments": {}},
        )
        assert "result" in body
        assert "content" in body["result"]
        assert len(body["result"]["content"]) >= 1

    def test_list_muscle_groups_content_is_text(self, client: TestClient):
        body = _mcp(
            client,
            "tools/call",
            {"name": "ironlog_list_muscle_groups", "arguments": {}},
        )
        first_item = body["result"]["content"][0]
        assert first_item["type"] == "text"
        assert isinstance(first_item["text"], str)


class TestMCPCallSearchExercises:
    """Tests for the ironlog_search_exercises tool."""

    def test_search_all_exercises_no_filter(self, client: TestClient):
        body = _mcp(
            client,
            "tools/call",
            {"name": "ironlog_search_exercises", "arguments": {"limit": 10}},
        )
        assert "result" in body
        content = body["result"]["content"][0]["text"]
        assert isinstance(content, str)

    def test_search_exercises_by_name(self, client: TestClient):
        body = _mcp(
            client,
            "tools/call",
            {"name": "ironlog_search_exercises", "arguments": {"query": "a"}},
        )
        assert "result" in body
        assert "content" in body["result"]

    def test_search_exercises_by_modality(self, client: TestClient):
        body = _mcp(
            client,
            "tools/call",
            {
                "name": "ironlog_search_exercises",
                "arguments": {"modality": "strength", "limit": 5},
            },
        )
        assert "result" in body
        assert "content" in body["result"]


class TestMCPCallGetExercise:
    """Tests for the ironlog_get_exercise tool."""

    def test_get_nonexistent_exercise_returns_error_flag(self, client: TestClient):
        body = _mcp(
            client,
            "tools/call",
            {"name": "ironlog_get_exercise", "arguments": {"exercise_id": "ex_does_not_exist"}},
        )
        assert "result" in body
        result = body["result"]
        assert result.get("isError") is True
        assert "not found" in result["content"][0]["text"]

    def test_get_exercise_with_seeded_id(self, client: TestClient):
        """Fetch the first available exercise from search and look it up by ID."""
        # First get an exercise id from search
        search_body = _mcp(
            client,
            "tools/call",
            {"name": "ironlog_search_exercises", "arguments": {"limit": 1}},
        )
        content_text = search_body["result"]["content"][0]["text"]
        # The text is a Python repr of a list; parse out the first id
        # e.g. "[{'id': 'ex_agachamento_livre', ...}]"
        import ast

        try:
            items = ast.literal_eval(content_text)
        except (ValueError, SyntaxError):
            pytest.skip("No seeded exercises available")

        if not items:
            pytest.skip("No seeded exercises available")

        exercise_id = items[0]["id"]

        body = _mcp(
            client,
            "tools/call",
            {"name": "ironlog_get_exercise", "arguments": {"exercise_id": exercise_id}},
        )
        assert "result" in body
        result = body["result"]
        assert result.get("isError") is not True
        detail_text = result["content"][0]["text"]
        assert exercise_id in detail_text


class TestMCPCallGetWorkoutSummary:
    """Tests for the ironlog_get_workout_summary tool."""

    def test_workout_summary_de_outro_usuario_e_recusado(self, client: TestClient):
        """Antes devolvia os números de quem fosse apontado no argumento."""
        body = _mcp(
            client,
            "tools/call",
            {
                "name": "ironlog_get_workout_summary",
                "arguments": {"user_id": "usr_nonexistent_xyz"},
            },
        )
        assert body["result"].get("isError") is True

    def test_workout_summary_do_proprio_usuario_sem_treino_devolve_zeros(self, client: TestClient):
        body = _mcp(client, "tools/call", {"name": "ironlog_get_workout_summary", "arguments": {}})
        assert "result" in body
        content_text = body["result"]["content"][0]["text"]
        import ast

        stats = ast.literal_eval(content_text)
        assert stats["total_sessions"] == 0
        assert stats["total_volume_kg"] == 0.0


class TestMCPUnknownMethod:
    """Tests for error handling of unknown methods."""

    def test_unknown_method_returns_rpc_error(self, client: TestClient):
        body = _mcp(client, "unknown/method")
        assert "error" in body
        assert body["error"]["code"] == -32601

    def test_unknown_tool_call_returns_rpc_error(self, client: TestClient):
        body = _mcp(
            client,
            "tools/call",
            {"name": "nonexistent_tool", "arguments": {}},
        )
        assert "error" in body
        assert body["error"]["code"] == -32601
