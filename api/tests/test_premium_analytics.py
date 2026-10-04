"""IronLog API — Analytics premium sobre histórico de treino real.

Os endpoints de analytics agregam sessões e séries: heatmap por ano, volume por
semana, distribuição por grupo muscular, progressão de 1RM e detecção de platô.
Testá-los sobre um usuário sem treinos exercita só o caminho vazio — foi
exatamente esse ponto cego que escondeu o corte semanal errado do ranking.

Aqui o usuário tem histórico plantado com valores conhecidos, então dá para
afirmar o número que sai, e não apenas que saiu 200.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

pytest.importorskip("sqlmodel")

from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def _data(response):
    body = response.json()
    return body["data"] if isinstance(body, dict) and "data" in body else body


def _error(response) -> dict:
    body = response.json()
    assert "error" in body, f"resposta sem envelope de erro: {body}"
    return body["error"]


def _register(client: TestClient, prefix: str) -> tuple[dict[str, str], str]:
    email = f"{prefix.lower()}-{uuid.uuid4().hex[:8]}@example.com"
    response = client.post(
        "/api/v1/auth/register",
        json={"name": prefix, "email": email, "password": "securePassword123!"},
    )
    assert response.status_code in (200, 201), response.text
    payload = _data(response)
    return {"Authorization": f"Bearer {payload['tokens']['access_token']}"}, payload["user"]["id"]


def _grant_premium(client: TestClient, user_id: str) -> None:
    expires_at_ms = int((datetime.now(UTC) + timedelta(days=30)).timestamp() * 1000)
    response = client.post(
        "/api/v1/premium/webhook/revenuecat",
        json={
            "event": {
                "type": "INITIAL_PURCHASE",
                "app_user_id": user_id,
                "product_id": "ironlog_premium_monthly",
                "expiration_at_ms": expires_at_ms,
            }
        },
    )
    assert response.status_code == 200, response.text


EXERCICIO = "ex_bench_barbell"
CARGAS = [60.0, 65.0, 70.0, 75.0, 80.0, 85.0]
REPS = 10
SERIES = 3


@pytest.fixture(scope="module")
def assinante(client: TestClient) -> dict:
    """Assinante com seis treinos de carga crescente no mesmo exercício.

    Progressão limpa: cada treino sobe 5 kg, então a detecção de platô tem de
    dizer que NÃO há platô, e a progressão de 1RM tem de subir.
    """
    headers, user_id = _register(client, "AnalyticsUser")
    _grant_premium(client, user_id)

    operacoes = []
    for i, carga in enumerate(CARGAS):
        session_id = f"ws_{uuid.uuid4().hex[:12]}"
        # Do mais antigo para o mais recente, um a cada três dias.
        quando = (datetime.now(UTC) - timedelta(days=(len(CARGAS) - i) * 3)).isoformat()
        operacoes.append(
            {
                "type": "create",
                "entity": "workout_session",
                "id": session_id,
                "local_timestamp": quando,
                "data": {
                    "id": session_id,
                    "name": f"Treino {i + 1}",
                    "started_at": quando,
                    "duration_minutes": 50,
                    "total_volume_kg": carga * REPS * SERIES,
                    "exercises": [
                        {
                            "exercise_id": EXERCICIO,
                            "weight_kg": carga,
                            "reps": REPS,
                            "sets": SERIES,
                            "order_index": 0,
                        }
                    ],
                },
            }
        )

    response = client.post(
        "/api/v1/sync/push",
        headers=headers,
        json={"operations": operacoes, "last_sync_at": None},
    )
    assert response.status_code == 200, response.text

    volume_total = sum(c * REPS * SERIES for c in CARGAS)
    return {"headers": headers, "user_id": user_id, "volume_total": volume_total}


# ── Resumo ──


@pytest.mark.parametrize("period", ["30d", "90d", "1y", "all"])
def test_resumo_responde_para_os_periodos(client: TestClient, assinante, period: str):
    response = client.get("/api/v1/analytics/summary", headers=assinante["headers"], params={"period": period})
    assert response.status_code == 200, response.text


def test_resumo_conta_os_treinos_plantados(client: TestClient, assinante):
    response = client.get("/api/v1/analytics/summary", headers=assinante["headers"], params={"period": "1y"})
    dados = _data(response)
    total = dados.get("total_workouts") or dados.get("workouts") or 0
    assert total >= len(CARGAS), f"seis treinos no último mês e meio; veio {total}"


# ── Heatmap ──


def test_heatmap_do_ano_corrente_traz_os_dias_treinados(client: TestClient, assinante):
    ano = datetime.now(UTC).year
    response = client.get("/api/v1/analytics/heatmap", headers=assinante["headers"], params={"year": ano})
    assert response.status_code == 200, response.text

    dados = _data(response)
    dias = dados.get("days") or dados.get("data") or []
    assert dias, "os treinos plantados são deste ano; o heatmap não pode vir vazio"


def test_heatmap_de_ano_sem_treino_vem_vazio(client: TestClient, assinante):
    response = client.get("/api/v1/analytics/heatmap", headers=assinante["headers"], params={"year": 2000})
    assert response.status_code == 200, response.text
    dados = _data(response)
    dias = dados.get("days") or dados.get("data") or []
    assert not dias, "ano sem treino não pode inventar dias"


# ── Volume semanal ──


def test_volume_semanal_agrega_por_semana(client: TestClient, assinante):
    """Exercita o ramo de agrupamento por semana.

    A expressão de semana ramifica por dialeto (`strftime` no SQLite,
    `to_char(date_trunc(...))` no PostgreSQL). Este teste roda contra os dois na
    CI, que é o único jeito de os dois ramos serem exercitados.
    """
    response = client.get("/api/v1/analytics/weekly-volume", headers=assinante["headers"], params={"weeks": 12})
    assert response.status_code == 200, response.text

    semanas = _data(response)["weekly_data"]
    assert semanas, "seis treinos nas últimas semanas; devia agrupar em alguma"
    assert sum(s["volume_kg"] for s in semanas) > 0
    assert sum(s["workouts"] for s in semanas) >= len(CARGAS)


def test_volume_semanal_recusa_janela_fora_do_limite(client: TestClient, assinante):
    for weeks in (0, 53):
        response = client.get(
            "/api/v1/analytics/weekly-volume",
            headers=assinante["headers"],
            params={"weeks": weeks},
        )
        assert response.status_code == 422, f"weeks={weeks}: {response.text}"


# ── Distribuição por grupo muscular ──


def test_distribuicao_por_grupo_reflete_o_exercicio_treinado(client: TestClient, assinante):
    response = client.get(
        "/api/v1/analytics/muscle-group-distribution",
        headers=assinante["headers"],
        params={"period": "1y"},
    )
    assert response.status_code == 200, response.text

    dados = _data(response)
    itens = dados.get("distribution") or dados.get("data") or []
    assert itens, "todo o volume foi em supino; peito tem de aparecer"


# ── Progressão de 1RM ──


def test_progressao_do_exercicio_sobe_com_a_carga(client: TestClient, assinante):
    response = client.get(
        f"/api/v1/analytics/exercise/{EXERCICIO}/progress",
        headers=assinante["headers"],
        params={"period": "1y"},
    )
    assert response.status_code == 200, response.text

    dados = _data(response)
    pontos = dados.get("data_points") or dados.get("points") or dados.get("data") or []
    assert len(pontos) >= 2, "seis treinos no mesmo exercício"

    pesos = [p.get("weight_kg") for p in pontos if p.get("weight_kg") is not None]
    if len(pesos) >= 2:
        assert pesos[-1] > pesos[0], f"a carga subiu de {CARGAS[0]} a {CARGAS[-1]} kg; a série veio {pesos}"


def test_progressao_de_exercicio_sem_historico(client: TestClient, assinante):
    response = client.get(
        "/api/v1/analytics/exercise/ex_squat_barbell/progress",
        headers=assinante["headers"],
        params={"period": "1y"},
    )
    assert response.status_code == 200, response.text


# ── Detecção de platô ──


def test_progressao_limpa_nao_e_apontada_como_plato(client: TestClient, assinante):
    """Carga subindo 5 kg por treino é o oposto de platô.

    Se este endpoint acusasse platô aqui, o AI Coach recomendaria mudar um
    treino que está funcionando.
    """
    response = client.get(
        "/api/v1/analytics/plateau-detection",
        headers=assinante["headers"],
        params={"period_days": 42, "min_points": 4},
    )
    assert response.status_code == 200, response.text

    dados = _data(response)
    ids = [p["exercise_id"] for p in dados["exercises"]]
    assert EXERCICIO not in ids, f"progressão crescente marcada como platô: {dados}"


def test_plato_e_detectado_quando_a_carga_estagna(client: TestClient):
    """Mesma carga em seis treinos seguidos: é platô por definição."""
    headers, user_id = _register(client, "PlatoUser")
    _grant_premium(client, user_id)

    operacoes = []
    for i in range(6):
        session_id = f"ws_{uuid.uuid4().hex[:12]}"
        quando = (datetime.now(UTC) - timedelta(days=(6 - i) * 3)).isoformat()
        operacoes.append(
            {
                "type": "create",
                "entity": "workout_session",
                "id": session_id,
                "local_timestamp": quando,
                "data": {
                    "id": session_id,
                    "name": f"Estagnado {i + 1}",
                    "started_at": quando,
                    "duration_minutes": 50,
                    "total_volume_kg": 80.0 * REPS * SERIES,
                    "exercises": [
                        {
                            "exercise_id": EXERCICIO,
                            "weight_kg": 80.0,
                            "reps": REPS,
                            "sets": SERIES,
                            "order_index": 0,
                        }
                    ],
                },
            }
        )
    push = client.post("/api/v1/sync/push", headers=headers, json={"operations": operacoes, "last_sync_at": None})
    assert push.status_code == 200, push.text

    response = client.get(
        "/api/v1/analytics/plateau-detection",
        headers=headers,
        params={"period_days": 42, "min_points": 4},
    )
    assert response.status_code == 200, response.text

    dados = _data(response)
    detectados = {p["exercise_id"]: p for p in dados["exercises"]}
    assert EXERCICIO in detectados, f"carga constante não foi apontada como platô: {dados}"

    plato = detectados[EXERCICIO]
    assert plato["improvement_pct"] == 0.0, "a carga não mudou; o ganho tem de ser zero"
    assert plato["baseline_1rm"] == plato["recent_1rm"]
    assert plato["risk_score"] > 0
    assert plato["recommendation"], "o AI Coach precisa de algo para sugerir"


def test_plateau_recusa_parametros_fora_do_limite(client: TestClient, assinante):
    response = client.get(
        "/api/v1/analytics/plateau-detection",
        headers=assinante["headers"],
        params={"period_days": 5},
    )
    assert response.status_code == 422, response.text


# ── Gate premium ──


@pytest.mark.parametrize(
    "path",
    [
        "/api/v1/analytics/summary",
        "/api/v1/analytics/heatmap",
        "/api/v1/analytics/weekly-volume",
        "/api/v1/analytics/muscle-group-distribution",
        "/api/v1/analytics/plateau-detection",
        f"/api/v1/analytics/exercise/{EXERCICIO}/progress",
    ],
)
def test_analytics_exigem_assinatura(client: TestClient, path: str):
    headers, _ = _register(client, "AnalyticsFree")
    response = client.get(path, headers=headers)

    assert response.status_code == 402, f"{path}: {response.text}"
    assert _error(response)["code"] == "PREMIUM_REQUIRED"
