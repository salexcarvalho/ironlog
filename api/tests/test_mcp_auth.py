"""IronLog API — O endpoint MCP servia dado de qualquer pessoa, sem credencial.

`POST /api/v1/mcp` não tinha dependência de autenticação nenhuma, e uma das
ferramentas — `ironlog_get_workout_summary` — declara `user_id` como argumento e
usava esse valor direto na consulta.

Reproduzido antes da correção, com um POST anônimo:

    {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
     "params": {"name": "ironlog_get_workout_summary",
                "arguments": {"user_id": "<id de qualquer usuário>"}}}

    → 200 {'total_sessions': 1, 'total_volume_kg': 12345.0,
           'avg_duration_minutes': 75.0}

Histórico de treino é dado pessoal de saúde — o projeto tem um módulo inteiro de
privacidade e `lgpd` é marcador bloqueador de release em `SPECS.md` §4.7.

Duas fugas menores no mesmo endpoint, encontradas junto:

- `ironlog_list_muscle_groups` devolvia todos os grupos, inclusive os que
  passaram a ser de academia;
- `ironlog_get_exercise` não filtrava `is_default` (a busca filtrava), então com
  o id em mãos dava para ler o exercício customizado de qualquer academia.
"""

from __future__ import annotations

import uuid
from datetime import datetime

import pytest
from fastapi.testclient import TestClient

pytest.importorskip("sqlmodel")

from sqlmodel import Session, create_engine

from app.core.config import settings
from app.main import app
from app.models.workout import WorkoutSessionModel

pytestmark = [pytest.mark.lgpd, pytest.mark.contract]

ROTA = "/api/v1/mcp"


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def _data(response):
    body = response.json()
    return body["data"] if isinstance(body, dict) and "data" in body else body


def _registrar(client: TestClient, prefixo: str) -> tuple[dict[str, str], str]:
    email = f"{prefixo}-{uuid.uuid4().hex[:8]}@example.com"
    resposta = client.post(
        "/api/v1/auth/register",
        json={"name": prefixo, "email": email, "password": "securePassword123!"},
    )
    assert resposta.status_code in (200, 201), resposta.text
    dados = _data(resposta)
    return {"Authorization": f"Bearer {dados['tokens']['access_token']}"}, dados["user"]["id"]


def _chamar(client: TestClient, ferramenta: str, argumentos: dict, headers: dict | None = None):
    return client.post(
        ROTA,
        headers=headers or {},
        json={
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": ferramenta, "arguments": argumentos},
        },
    )


def _texto(resposta) -> str:
    return _data(resposta)["result"]["content"][0]["text"]


@pytest.fixture(scope="module")
def vitima(client: TestClient) -> dict:
    headers, user_id = _registrar(client, "McpVitima")
    engine = create_engine(settings.database_url_sync)
    with Session(engine) as db:
        db.add(
            WorkoutSessionModel(
                id=f"ws_{uuid.uuid4().hex[:10]}",
                user_id=user_id,
                name="Treino secreto",
                started_at=datetime(2026, 9, 1, 10),
                duration_minutes=75,
                total_volume_kg=12345.0,
            )
        )
        db.commit()
    engine.dispose()
    return {"headers": headers, "id": user_id}


# ── O endpoint agora exige credencial ──


@pytest.mark.parametrize(
    "metodo",
    ["initialize", "tools/list"],
)
def test_endpoint_recusa_chamada_anonima(client: TestClient, metodo: str):
    resposta = client.post(ROTA, json={"jsonrpc": "2.0", "id": 1, "method": metodo})
    assert resposta.status_code in (401, 403), resposta.text


def test_resumo_de_treino_anonimo_e_recusado(client: TestClient, vitima):
    """Era o buraco: 200 com o histórico da vítima, sem credencial nenhuma."""
    resposta = _chamar(client, "ironlog_get_workout_summary", {"user_id": vitima["id"]})
    assert resposta.status_code in (401, 403), resposta.text
    assert "12345" not in resposta.text


# ── Autenticado, mas só sobre si ──


def test_usuario_le_o_proprio_resumo(client: TestClient, vitima):
    resposta = _chamar(client, "ironlog_get_workout_summary", {}, vitima["headers"])
    assert resposta.status_code == 200, resposta.text
    texto = _texto(resposta)
    assert vitima["id"] in texto
    assert "12345" in texto


def test_usuario_pode_passar_o_proprio_id(client: TestClient, vitima):
    """O argumento continua no protocolo — só não serve para apontar outra pessoa."""
    resposta = _chamar(client, "ironlog_get_workout_summary", {"user_id": vitima["id"]}, vitima["headers"])
    assert resposta.status_code == 200, resposta.text
    assert "12345" in _texto(resposta)


def test_usuario_autenticado_nao_le_o_resumo_de_outro(client: TestClient, vitima):
    bisbilhoteiro, _ = _registrar(client, "McpBisbilhoteiro")
    resposta = _chamar(client, "ironlog_get_workout_summary", {"user_id": vitima["id"]}, bisbilhoteiro)

    assert resposta.status_code == 200, resposta.text
    resultado = _data(resposta)["result"]
    assert resultado.get("isError") is True
    assert "12345" not in resposta.text


def test_resumo_sem_argumento_usa_quem_chamou(client: TestClient):
    novato, novato_id = _registrar(client, "McpNovato")
    resposta = _chamar(client, "ironlog_get_workout_summary", {}, novato)
    assert resposta.status_code == 200, resposta.text
    texto = _texto(resposta)
    assert novato_id in texto
    assert "'total_sessions': 0" in texto


# ── Catálogo: só o global ──


def test_grupo_muscular_de_academia_nao_sai_pelo_mcp(client: TestClient):
    dono, _ = _registrar(client, "McpDono")
    academia = client.post(
        "/api/v1/management/gyms",
        headers=dono,
        params={"name": "McpGym", "slug": f"mcp-{uuid.uuid4().hex[:8]}"},
    )
    assert academia.status_code == 200, academia.text
    contexto = {**dono, "X-Gym-Id": _data(academia)["id"]}

    nome = f"Grupo privado {uuid.uuid4().hex[:6]}"
    criado = client.post("/api/v1/management/muscle-groups", headers=contexto, json={"name": nome})
    assert criado.status_code == 200, criado.text

    resposta = _chamar(client, "ironlog_list_muscle_groups", {}, dono)
    assert resposta.status_code == 200, resposta.text
    assert nome not in _texto(resposta), "grupo de academia apareceu no catálogo público do MCP"


def test_exercicio_customizado_de_academia_nao_sai_pelo_mcp(client: TestClient):
    """A busca filtrava `is_default`; o get por id não — e o id basta."""
    dono, _ = _registrar(client, "McpDonoEx")
    academia = client.post(
        "/api/v1/management/gyms",
        headers=dono,
        params={"name": "McpGymEx", "slug": f"mcpex-{uuid.uuid4().hex[:8]}"},
    )
    assert academia.status_code == 200, academia.text
    contexto = {**dono, "X-Gym-Id": _data(academia)["id"]}

    nome = f"Exercicio privado {uuid.uuid4().hex[:6]}"
    criado = client.post("/api/v1/management/exercises", headers=contexto, json={"name": nome})
    assert criado.status_code in (200, 201), criado.text
    exercise_id = _data(criado)["id"]

    resposta = _chamar(client, "ironlog_get_exercise", {"exercise_id": exercise_id}, dono)
    assert resposta.status_code == 200, resposta.text
    assert _data(resposta)["result"].get("isError") is True
    assert nome not in resposta.text


def test_busca_de_exercicio_global_continua_funcionando(client: TestClient):
    """Contraprova: o catálogo global segue servido."""
    headers, _ = _registrar(client, "McpBusca")
    resposta = _chamar(client, "ironlog_search_exercises", {"limit": 5}, headers)
    assert resposta.status_code == 200, resposta.text
    assert "'id':" in _texto(resposta)
