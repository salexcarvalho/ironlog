"""IronLog API — Contrato do app Flutter contra `/sync` (`API_PLAN.md` §5).

O dashboard tem `test_chamadas_do_dashboard.py`, que confere que toda rota
chamada pelo cliente existe, e tem E2E de navegador contra a API real. O app não
tem nem um nem outro: `flutter test` roda contra `MockClient`, e a suíte da API
roda contra payloads escritos aqui — os dois lados podem divergir em silêncio, e
ninguém percebe até um usuário perder treino.

Este arquivo fecha essa fresta sem emulador: monta exatamente o payload que
`CloudSyncService.push` envia e exige que a API o aceite inteiro. Para que o
teste não envelheça enquanto o app muda, as chaves não são só copiadas — são
**lidas do arquivo Dart** e comparadas com as usadas aqui. Mexer no app sem
mexer na API derruba isto.

Era exatamente esse o buraco em que as conquistas caíam: o app tem um catálogo
próprio, a API só aceita conquista de academia, e toda operação voltava
`status: "error"` sem nada apontar.

Marcador `client`: contrato visto do lado de quem chama.
"""

from __future__ import annotations

import re
import uuid
from datetime import UTC, datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app

pytestmark = pytest.mark.client

RAIZ = Path(__file__).resolve().parents[2]
SERVICO_DART = RAIZ / "app" / "lib" / "core" / "services" / "cloud_sync_service.dart"


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def _data(resposta):
    corpo = resposta.json()
    return corpo["data"] if isinstance(corpo, dict) and "data" in corpo else corpo


def _registrar(client: TestClient, nome: str) -> dict[str, str]:
    email = f"{nome.lower()}-{uuid.uuid4().hex[:8]}@example.com"
    resposta = client.post(
        "/api/v1/auth/register",
        json={"name": nome, "email": email, "password": "securePassword123!"},
    )
    assert resposta.status_code in (200, 201), resposta.text
    return {"Authorization": f"Bearer {_data(resposta)['tokens']['access_token']}"}


def _chaves_do_map_dart(nome_da_funcao: str) -> set[str]:
    """Chaves literais de um `Map<String, dynamic> _xToMap(...)` do Dart.

    Ler do arquivo é o que impede este teste de virar uma cópia velha: se o app
    passar a mandar outro campo, a comparação abaixo acusa.
    """
    fonte = SERVICO_DART.read_text(encoding="utf-8")
    inicio = fonte.index(f"Map<String, dynamic> {nome_da_funcao}(")
    corpo = fonte[inicio : fonte.index("\n  }", inicio)]
    # Só o primeiro nível: as chaves de `exercises` são conferidas à parte.
    return set(re.findall(r"^      '([a-z_]+)':", corpo, re.MULTILINE))


AGORA = datetime.now(UTC).isoformat()


def _um_exercicio_real(client: TestClient, headers: dict[str, str]) -> str:
    """Id de um exercício que o servidor tem de verdade.

    Inventar `ex_1` fazia este teste passar em SQLite e falhar em Postgres: só o
    segundo aplica chave estrangeira, e a operação inteira voltava `error`. O
    app manda ids do catálogo que sincronizou, então usar um real também é o
    caso fiel.
    """
    resposta = client.get("/api/v1/exercises", headers=headers, params={"limit": 1})
    assert resposta.status_code == 200, resposta.text
    corpo = _data(resposta)
    itens = corpo["items"] if isinstance(corpo, dict) and "items" in corpo else corpo
    assert itens, "o seed de exercícios precisa ter rodado"
    return itens[0]["id"]


def _sessao(identificador: str, exercise_id: str) -> dict:
    """Espelho de `_sessionToMap` + a operação que o app monta em volta."""
    return {
        "type": "create",
        "entity": "workout_session",
        "id": identificador,
        "local_timestamp": AGORA,
        "data": {
            "id": identificador,
            "name": "Treino A",
            "template_id": None,
            "started_at": AGORA,
            "finished_at": AGORA,
            "duration_minutes": 45,
            "total_volume_kg": 1800.0,
            "notes": None,
            "exercises": [
                {
                    "id": f"wse_{uuid.uuid4().hex[:8]}",
                    "exercise_id": exercise_id,
                    "weight_kg": 60.0,
                    "reps": 10,
                    "sets": 3,
                    "order_index": 0,
                    "notes": None,
                }
            ],
        },
    }


def _modelo(identificador: str, exercise_id: str) -> dict:
    """Espelho de `_templateToMap`."""
    return {
        "type": "create",
        "entity": "workout_template",
        "id": identificador,
        "local_timestamp": AGORA,
        "data": {
            "id": identificador,
            "name": "Peito e tríceps",
            "description": None,
            "exercises": [
                {
                    "id": f"tplex_{uuid.uuid4().hex[:8]}",
                    "exercise_id": exercise_id,
                    "order_index": 0,
                    "default_weight_kg": 40.0,
                    "default_reps": 12,
                    "default_sets": 4,
                }
            ],
        },
    }


def _sequencia(identificador: str) -> dict:
    return {
        "type": "update",
        "entity": "streak",
        "id": identificador,
        "local_timestamp": AGORA,
        "data": {
            "current_streak": 4,
            "longest_streak": 9,
            "last_workout_date": AGORA,
        },
    }


def _nivel(identificador: str) -> dict:
    """Espelho de `_levelToMap`."""
    return {
        "type": "update",
        "entity": "user_level",
        "id": identificador,
        "local_timestamp": AGORA,
        "data": {"id": identificador, "level": 3, "xp": 450, "title": "Dedicado"},
    }


def test_o_push_do_app_e_aceito_inteiro(client: TestClient):
    """Nenhuma operação do lote pode voltar diferente de `ok`."""
    headers = _registrar(client, "ContratoApp")
    exercicio = _um_exercicio_real(client, headers)
    operacoes = [
        _sessao(f"ws_{uuid.uuid4().hex[:10]}", exercicio),
        _modelo(f"tpl_{uuid.uuid4().hex[:10]}", exercicio),
        _sequencia(f"st_{uuid.uuid4().hex[:10]}"),
        _nivel(f"lv_{uuid.uuid4().hex[:10]}"),
    ]

    resposta = client.post(
        "/api/v1/sync/push",
        headers=headers,
        json={"operations": operacoes, "last_sync_at": None},
    )
    assert resposta.status_code == 200, resposta.text

    corpo = _data(resposta)
    recusadas = [
        (op["entity"], item["status"])
        for op, item in zip(operacoes, corpo["synced"], strict=True)
        if item["status"] != "ok"
    ]
    assert recusadas == [], f"o app manda e a API recusa: {recusadas}"


def test_o_pull_devolve_o_que_o_app_le(client: TestClient):
    """As chaves que `CloudRestoreService` procura precisam existir."""
    headers = _registrar(client, "ContratoAppPull")
    exercicio = _um_exercicio_real(client, headers)
    client.post(
        "/api/v1/sync/push",
        headers=headers,
        json={
            "operations": [_sessao(f"ws_{uuid.uuid4().hex[:10]}", exercicio)],
            "last_sync_at": None,
        },
    )

    corpo = _data(client.get("/api/v1/sync/pull", headers=headers))
    for chave in ("workout_sessions", "workout_templates", "streak", "level", "has_more"):
        assert chave in corpo, f"`{chave}` some e o restore do app deixa de trazer essa parte"


def test_as_chaves_da_sessao_nao_mudaram_no_app(client: TestClient):
    """Se `_sessionToMap` ganhar ou perder campo, este teste avisa."""
    do_app = _chaves_do_map_dart("_sessionToMap")
    daqui = set(_sessao("ws_1", "ex_qualquer")["data"]) - {"exercises"}
    assert do_app - {"exercises"} == daqui, "o app mudou o payload de treino e este contrato ficou para trás"


def test_as_chaves_do_modelo_nao_mudaram_no_app(client: TestClient):
    do_app = _chaves_do_map_dart("_templateToMap")
    daqui = set(_modelo("tpl_1", "ex_qualquer")["data"]) - {"exercises"}
    assert do_app - {"exercises"} == daqui


def test_as_chaves_do_nivel_nao_mudaram_no_app(client: TestClient):
    assert _chaves_do_map_dart("_levelToMap") == set(_nivel("lv_1")["data"])
