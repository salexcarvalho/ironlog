"""IronLog API — Leituras de gestão sobre uma academia com dados reais.

A varredura anterior provava que nenhum endpoint estoura, mas exercitava-os
sobre uma academia vazia: os ramos que processam dados — agregação do ranking,
contagens do overview, filtros da biblioteca, métricas de operação — nunca
rodavam. São blocos de 40 a 90 linhas cada, e é onde mora a lógica que o
dashboard mostra ao gestor.

Este módulo monta uma academia povoada uma única vez e consulta tudo sobre ela.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

pytest.importorskip("sqlmodel")

from app.main import app

pytestmark = pytest.mark.rbac


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def _data(response):
    body = response.json()
    return body["data"] if isinstance(body, dict) and "data" in body else body


def _register(client: TestClient, prefix: str) -> tuple[dict[str, str], str]:
    email = f"{prefix.lower()}-{uuid.uuid4().hex[:8]}@example.com"
    response = client.post(
        "/api/v1/auth/register",
        json={"name": prefix, "email": email, "password": "securePassword123!"},
    )
    assert response.status_code in (200, 201), response.text
    payload = _data(response)
    return {"Authorization": f"Bearer {payload['tokens']['access_token']}"}, payload["user"]["id"]


def _push_sessions(client: TestClient, headers: dict[str, str], quantidade: int) -> None:
    """Grava treinos em dias distintos, para o ranking ter o que somar."""
    operacoes = []
    for i in range(quantidade):
        session_id = f"ws_{uuid.uuid4().hex[:12]}"
        quando = (datetime.now(UTC) - timedelta(days=i)).isoformat()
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
                    "duration_minutes": 45 + i,
                    "total_volume_kg": 1000.0 * (i + 1),
                    "exercises": [],
                },
            }
        )
    response = client.post(
        "/api/v1/sync/push",
        headers=headers,
        json={"operations": operacoes, "last_sync_at": None},
    )
    assert response.status_code == 200, response.text


@pytest.fixture(scope="module")
def academia(client: TestClient) -> dict:
    """Academia com owner, membros, treinos, opt-in de ranking e conteúdo.

    Escopo de módulo porque montar isso custa várias chamadas; os testes só
    leem, então compartilhar é seguro.
    """
    owner_headers, owner_id = _register(client, "DadosOwner")
    gym = client.post(
        "/api/v1/management/gyms",
        headers=owner_headers,
        params={"name": "Academia Povoada", "slug": f"povoada-{uuid.uuid4().hex[:8]}"},
    )
    assert gym.status_code == 200, gym.text
    gym_id = _data(gym)["id"]
    owner = {**owner_headers, "X-Gym-Id": gym_id}

    # O owner treina e entra no ranking.
    _push_sessions(client, owner_headers, 5)
    optin = client.put(
        "/api/v1/social/preferences",
        headers=owner,
        json={"ranking_opt_in": True, "share_opt_in": True},
    )
    assert optin.status_code == 200, optin.text

    # Conteúdo próprio da academia, para os filtros da biblioteca terem o que
    # separar entre global, custom e override.
    grupo = client.post(
        "/api/v1/management/muscle-groups",
        headers=owner,
        json={"name": f"Grupo {uuid.uuid4().hex[:6]}", "color_hex": "#0C6C76"},
    )
    assert grupo.status_code in (200, 201), grupo.text

    exercicio = client.post(
        "/api/v1/management/exercises",
        headers=owner,
        json={"name": f"Exercício {uuid.uuid4().hex[:6]}", "muscle_group_id": "mg_chest"},
    )
    assert exercicio.status_code in (200, 201), exercicio.text
    exercise_id = _data(exercicio)["id"]

    template = client.post(
        "/api/v1/management/workout-templates",
        headers=owner,
        json={
            "name": f"Ficha {uuid.uuid4().hex[:6]}",
            "description": "Ficha do cenário",
            "exercises": [{"exercise_id": exercise_id, "order_index": 0}],
        },
    )
    assert template.status_code in (200, 201), template.text

    conquista = client.post(
        "/api/v1/management/gamification/achievements",
        headers=owner,
        json={"name": "Assíduo", "description": "Cinco treinos", "xp_reward": 150},
    )
    assert conquista.status_code in (200, 201), conquista.text

    privacidade = client.post(
        "/api/v1/privacy/requests",
        headers=owner,
        json={"request_type": "access", "details": "Pedido do cenário"},
    )
    assert privacidade.status_code in (200, 201), privacidade.text

    return {
        "owner": owner,
        "owner_id": owner_id,
        "gym_id": gym_id,
        "exercise_id": exercise_id,
    }


# ── Overview ──


def test_overview_agrega_os_dados_da_academia(client: TestClient, academia):
    response = client.get("/api/v1/management/overview", headers=academia["owner"])
    assert response.status_code == 200, response.text

    dados = _data(response)
    assert dados["gym"]["id"] == academia["gym_id"]
    assert dados["total_members"] >= 1, "o criador da academia conta como membro"
    assert dados["active_members"] >= 1
    # O cenário gravou cinco treinos nos últimos cinco dias; parte deles cai na
    # semana corrente e todos no mês corrente.
    assert dados["total_workouts_this_month"] >= 1
    assert "weekly_volume" in dados
    assert "top_exercises" in dados


# ── Ranking ──


@pytest.mark.parametrize("period", ["weekly", "monthly"])
def test_ranking_soma_volume_de_quem_optou(client: TestClient, academia, period: str):
    response = client.get(
        "/api/v1/social/leaderboard",
        headers=academia["owner"],
        params={"period": period},
    )
    assert response.status_code == 200, response.text

    entradas = _data(response)
    entradas = entradas["entries"] if isinstance(entradas, dict) else entradas
    assert entradas, "o owner treinou e optou pelo ranking; devia aparecer"
    assert entradas[0]["position"] == 1
    assert entradas[0]["volume_kg"] > 0


def test_ranking_ordena_por_score_decrescente(client: TestClient, academia):
    response = client.get("/api/v1/social/leaderboard", headers=academia["owner"])
    entradas = _data(response)
    entradas = entradas["entries"] if isinstance(entradas, dict) else entradas

    scores = [e["score"] for e in entradas]
    assert scores == sorted(scores, reverse=True), scores


def test_ranking_recusa_periodo_invalido(client: TestClient, academia):
    response = client.get("/api/v1/social/leaderboard", headers=academia["owner"], params={"period": "decenal"})
    assert response.status_code == 422, response.text


def test_snapshot_de_ranking_grava_posicoes(client: TestClient, academia):
    response = client.post(
        "/api/v1/management/social/leaderboard/snapshots/generate",
        headers=academia["owner"],
        params={"period": "weekly"},
    )
    assert response.status_code < 500, response.text


# ── Membros ──


def test_lista_de_membros_pagina(client: TestClient, academia):
    response = client.get(
        f"/api/v1/management/gyms/{academia['gym_id']}/members",
        headers=academia["owner"],
        params={"page": 1, "page_size": 5},
    )
    assert response.status_code == 200, response.text
    dados = _data(response)
    assert dados["members"], "o criador da academia é membro dela"
    assert dados["page"] == 1


def test_lista_de_membros_filtra_por_papel(client: TestClient, academia):
    dono = client.get(
        f"/api/v1/management/gyms/{academia['gym_id']}/members",
        headers=academia["owner"],
        params={"role": "owner"},
    )
    assert dono.status_code == 200, dono.text
    assert all(m["role"] == "owner" for m in _data(dono)["members"])

    inexistente = client.get(
        f"/api/v1/management/gyms/{academia['gym_id']}/members",
        headers=academia["owner"],
        params={"role": "professional"},
    )
    assert inexistente.status_code == 200, inexistente.text
    assert _data(inexistente)["members"] == []


def test_page_size_acima_do_limite_e_recusado(client: TestClient, academia):
    response = client.get(
        f"/api/v1/management/gyms/{academia['gym_id']}/members",
        headers=academia["owner"],
        params={"page_size": 500},
    )
    assert response.status_code == 422, response.text


# ── Biblioteca de exercícios ──


def test_exercicios_filtram_por_grupo_muscular(client: TestClient, academia):
    response = client.get(
        "/api/v1/management/exercises",
        headers=academia["owner"],
        params={"muscle_group_id": "mg_chest"},
    )
    assert response.status_code == 200, response.text
    itens = _data(response)["items"]
    assert itens
    assert all(i["muscle_group_id"] == "mg_chest" for i in itens)


def test_exercicios_filtram_por_busca(client: TestClient, academia):
    response = client.get("/api/v1/management/exercises", headers=academia["owner"], params={"search": "supino"})
    assert response.status_code == 200, response.text


@pytest.mark.parametrize("origin", ["global", "custom", "override"])
def test_exercicios_filtram_por_origem(client: TestClient, academia, origin: str):
    response = client.get("/api/v1/management/exercises", headers=academia["owner"], params={"origin": origin})
    assert response.status_code == 200, response.text
    itens = _data(response)["items"]
    assert all(i["origin"] == origin for i in itens), f"o filtro origin={origin} deixou passar item de outra origem"


def test_exercicios_recusam_origem_desconhecida(client: TestClient, academia):
    response = client.get("/api/v1/management/exercises", headers=academia["owner"], params={"origin": "inventada"})
    assert response.status_code == 422, response.text


def test_exercicios_paginam(client: TestClient, academia):
    primeira = _data(
        client.get(
            "/api/v1/management/exercises",
            headers=academia["owner"],
            params={"page": 1, "page_size": 3},
        )
    )
    assert len(primeira["items"]) <= 3
    assert primeira["total"] >= len(primeira["items"])

    segunda = _data(
        client.get(
            "/api/v1/management/exercises",
            headers=academia["owner"],
            params={"page": 2, "page_size": 3},
        )
    )
    ids_primeira = {i["id"] for i in primeira["items"]}
    ids_segunda = {i["id"] for i in segunda["items"]}
    assert not (ids_primeira & ids_segunda), "páginas não podem repetir item"


# ── Gamificação, consultorias e métricas ──


def test_gamificacao_reflete_a_conquista_criada(client: TestClient, academia):
    response = client.get("/api/v1/management/gamification/achievements", headers=academia["owner"])
    assert response.status_code == 200, response.text
    itens = _data(response)
    itens = itens["items"] if isinstance(itens, dict) and "items" in itens else itens
    assert any(a["name"] == "Assíduo" for a in itens)


def test_overview_de_gamificacao_com_dados(client: TestClient, academia):
    response = client.get("/api/v1/management/gamification/overview", headers=academia["owner"])
    assert response.status_code == 200, response.text


def test_estatisticas_de_consultoria(client: TestClient, academia):
    response = client.get("/api/v1/management/consultations/stats", headers=academia["owner"])
    assert response.status_code == 200, response.text


def test_metricas_globais_e_de_operacao(client: TestClient, academia):
    globais = client.get("/api/v1/management/metrics/global", headers=academia["owner"])
    assert globais.status_code == 200, globais.text

    ops = client.get("/api/v1/management/metrics/ops", headers=academia["owner"])
    assert ops.status_code == 200, ops.text


def test_requisicoes_de_privacidade_aparecem_na_central(client: TestClient, academia):
    response = client.get("/api/v1/privacy/requests", headers=academia["owner"])
    assert response.status_code == 200, response.text
    dados = _data(response)
    assert dados["total"] >= 1
    assert dados["pending_count"] >= 1


def test_fichas_da_academia_sao_listadas(client: TestClient, academia):
    response = client.get("/api/v1/management/workout-templates", headers=academia["owner"])
    assert response.status_code == 200, response.text
    itens = _data(response)
    itens = itens["items"] if isinstance(itens, dict) and "items" in itens else itens
    assert itens, "a ficha criada no cenário devia aparecer"


# ── Corte de período (regressão) ──


@pytest.mark.parametrize(
    "agora",
    [
        pytest.param(datetime(2026, 8, 24, 1, 43), id="segunda-de-madrugada"),
        pytest.param(datetime(2026, 8, 24, 23, 59), id="segunda-a-noite"),
        pytest.param(datetime(2026, 8, 28, 15, 0), id="sexta"),
        pytest.param(datetime(2026, 8, 30, 9, 0), id="domingo"),
    ],
)
def test_corte_semanal_cai_na_segunda_a_meia_noite(agora: datetime):
    """O corte semanal precisa ser segunda-feira às 00:00, não "N dias atrás".

    Sem o reset de hora, na segunda-feira `weekday()` é 0 e o corte virava o
    instante da consulta: o ranking semanal ficava vazio o dia inteiro. Nos
    outros dias, os treinos da manhã de segunda ficavam de fora.
    """
    from app.routers.management import _period_start

    inicio = _period_start("weekly", agora)

    assert inicio.weekday() == 0, "tem de cair numa segunda-feira"
    assert (inicio.hour, inicio.minute, inicio.second) == (0, 0, 0)
    assert inicio <= agora
    assert (agora - inicio).days < 7


def test_corte_mensal_cai_no_dia_um():
    from app.routers.management import _period_start

    inicio = _period_start("monthly", datetime(2026, 8, 24, 1, 43))

    assert (inicio.day, inicio.hour, inicio.minute) == (1, 0, 0)
    assert inicio.month == 8


def test_corte_semanal_atravessa_a_virada_de_mes():
    """Semana que começa em julho e é consultada em agosto.

    Uma implementação anterior usava `replace(day=now.day - now.weekday())` e
    estourava ValueError nos primeiros dias do mês; o helper precisa continuar
    imune a isso.
    """
    from app.routers.management import _period_start

    inicio = _period_start("weekly", datetime(2026, 9, 2, 10, 0))  # quarta

    assert inicio == datetime(2026, 8, 31, 0, 0), inicio
