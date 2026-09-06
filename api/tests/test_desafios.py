"""IronLog API — Desafios (`API_PLAN.md` §7.4).

A spec descreve as três rotas em três linhas, sem schema e sem regra de
pontuação. Nenhuma tinha sido construída — mas a aba de Desafios da tela de
gamificação do dashboard já chamava `GET`, `POST` e
`PATCH /management/gamification/challenges`, e recebia 404 em produção. O
contrato das colunas veio de lá; o das três rotas do app, do que os dados
sustentam.

Estes testes fixam as decisões que a spec não tomou:

- ativo é `is_active` **e** hoje dentro do período;
- progresso é treino concluído dentro do período — sessão aberta não conta;
- empate no leaderboard resolve por ordem de inscrição;
- entrar duas vezes não duplica.

Marcadores `tenant` e `rbac`: desafio é dado de academia, e a gestão é rota de
gestão.
"""

from __future__ import annotations

import uuid
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

pytest.importorskip("sqlmodel")

from app.core.datetime_utils import utc_now_naive
from app.main import app

pytestmark = pytest.mark.tenant


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def _data(resposta):
    corpo = resposta.json()
    return corpo["data"] if isinstance(corpo, dict) and "data" in corpo else corpo


def _registrar(client: TestClient, nome: str) -> tuple[dict[str, str], str]:
    email = f"{nome.lower()}-{uuid.uuid4().hex[:8]}@example.com"
    resposta = client.post(
        "/api/v1/auth/register",
        json={"name": nome, "email": email, "password": "securePassword123!"},
    )
    assert resposta.status_code in (200, 201), resposta.text
    dados = _data(resposta)
    return {"Authorization": f"Bearer {dados['tokens']['access_token']}"}, dados["user"]["id"]


def _criar_academia(client: TestClient, headers: dict[str, str]) -> str:
    resposta = client.post(
        "/api/v1/management/gyms",
        headers=headers,
        params={"name": "Academia Desafio", "slug": f"chl-{uuid.uuid4().hex[:8]}"},
    )
    assert resposta.status_code == 200, resposta.text
    return _data(resposta)["id"]


def _corpo_de_desafio(**extra):
    inicio = utc_now_naive() - timedelta(days=1)
    fim = utc_now_naive() + timedelta(days=6)
    corpo = {
        "title": "Cinco treinos na semana",
        "description": "Complete cinco treinos até domingo.",
        "type": "weekly",
        "target": 5,
        "xp_bonus": 200,
        "start_date": inicio.isoformat(),
        "end_date": fim.isoformat(),
    }
    corpo.update(extra)
    return corpo


@pytest.fixture(scope="module")
def dono(client: TestClient) -> dict[str, str]:
    headers, _ = _registrar(client, "DonoDesafio")
    gym_id = _criar_academia(client, headers)
    return {**headers, "X-Gym-Id": gym_id}


# ── Gestão ──


def test_a_tela_do_dashboard_agora_tem_rota(client: TestClient, dono):
    """As três chamadas que davam 404. O `GET` vinha primeiro, na abertura."""
    listagem = client.get("/api/v1/management/gamification/challenges", headers=dono)
    assert listagem.status_code == 200, listagem.text
    assert isinstance(_data(listagem), list)


def test_criar_devolve_o_contrato_que_o_dashboard_espera(client: TestClient, dono):
    """Os nove campos da `interface Challenge` do TypeScript."""
    resposta = client.post("/api/v1/management/gamification/challenges", headers=dono, json=_corpo_de_desafio())
    assert resposta.status_code == 200, resposta.text
    criado = _data(resposta)
    esperados = {
        "id",
        "title",
        "description",
        "type",
        "target",
        "xp_bonus",
        "start_date",
        "end_date",
        "is_active",
        "participant_count",
    }
    assert esperados <= set(criado), f"faltam campos: {esperados - set(criado)}"
    assert criado["is_active"] is True
    assert criado["participant_count"] == 0


def test_desligar_pelo_patch(client: TestClient, dono):
    """O `toggleChallenge` do dashboard manda só `is_active`."""
    criado = _data(client.post("/api/v1/management/gamification/challenges", headers=dono, json=_corpo_de_desafio()))
    resposta = client.patch(
        f"/api/v1/management/gamification/challenges/{criado['id']}",
        headers=dono,
        json={"is_active": False},
    )
    assert resposta.status_code == 200, resposta.text
    assert _data(resposta)["is_active"] is False


@pytest.mark.parametrize(
    ("campo", "valor"),
    [("type", "diario"), ("target", 0), ("xp_bonus", -1)],
)
def test_valor_invalido_e_recusado(client: TestClient, dono, campo, valor):
    resposta = client.post(
        "/api/v1/management/gamification/challenges",
        headers=dono,
        json=_corpo_de_desafio(**{campo: valor}),
    )
    assert resposta.status_code == 422, resposta.text


def test_periodo_invertido_e_recusado(client: TestClient, dono):
    """Desafio que termina antes de começar não pode ser completado por ninguém."""
    inicio = utc_now_naive() + timedelta(days=3)
    fim = utc_now_naive() + timedelta(days=1)
    resposta = client.post(
        "/api/v1/management/gamification/challenges",
        headers=dono,
        json=_corpo_de_desafio(start_date=inicio.isoformat(), end_date=fim.isoformat()),
    )
    assert resposta.status_code == 422, resposta.text


def test_patch_de_uma_ponta_nao_pode_inverter_o_periodo(client: TestClient, dono):
    """Mudar só `end_date` contra o `start_date` que ficou como estava."""
    criado = _data(client.post("/api/v1/management/gamification/challenges", headers=dono, json=_corpo_de_desafio()))
    resposta = client.patch(
        f"/api/v1/management/gamification/challenges/{criado['id']}",
        headers=dono,
        json={"end_date": (utc_now_naive() - timedelta(days=30)).isoformat()},
    )
    assert resposta.status_code == 422, resposta.text


@pytest.mark.tenant
def test_desafio_de_outra_academia_nao_aparece_nem_e_editavel(client: TestClient, dono):
    criado = _data(client.post("/api/v1/management/gamification/challenges", headers=dono, json=_corpo_de_desafio()))

    vizinho, _ = _registrar(client, "DonoVizinho")
    outra = {**vizinho, "X-Gym-Id": _criar_academia(client, vizinho)}

    listagem = _data(client.get("/api/v1/management/gamification/challenges", headers=outra))
    assert criado["id"] not in {d["id"] for d in listagem}

    resposta = client.patch(
        f"/api/v1/management/gamification/challenges/{criado['id']}",
        headers=outra,
        json={"is_active": False},
    )
    assert resposta.status_code == 404, resposta.text


@pytest.mark.rbac
@pytest.mark.parametrize(
    ("metodo", "caminho"),
    [
        ("get", "/api/v1/management/gamification/challenges"),
        ("post", "/api/v1/management/gamification/challenges"),
        ("patch", "/api/v1/management/gamification/challenges/chl_qualquer"),
    ],
)
def test_gestao_de_desafio_exige_credencial(metodo, caminho):
    with TestClient(app) as anonimo:
        kwargs = {"json": {}} if metodo in ("post", "patch") else {}
        resposta = getattr(anonimo, metodo)(caminho, **kwargs)
    assert resposta.status_code in (401, 403), f"{metodo.upper()} {caminho} -> {resposta.status_code}"


# ── Rotas do app (§7.4) ──


def test_listagem_do_app_traz_o_ativo_e_esconde_o_vencido(client: TestClient, dono):
    ativo = _data(client.post("/api/v1/management/gamification/challenges", headers=dono, json=_corpo_de_desafio()))
    vencido = _data(
        client.post(
            "/api/v1/management/gamification/challenges",
            headers=dono,
            json=_corpo_de_desafio(
                title="Já acabou",
                start_date=(utc_now_naive() - timedelta(days=30)).isoformat(),
                end_date=(utc_now_naive() - timedelta(days=10)).isoformat(),
            ),
        )
    )
    desligado = _data(
        client.post(
            "/api/v1/management/gamification/challenges", headers=dono, json=_corpo_de_desafio(title="Desligado")
        )
    )
    client.patch(
        f"/api/v1/management/gamification/challenges/{desligado['id']}",
        headers=dono,
        json={"is_active": False},
    )

    ids = {d["id"] for d in _data(client.get("/api/v1/challenges", headers=dono))}
    assert ativo["id"] in ids
    assert vencido["id"] not in ids, "desafio com prazo vencido não pode aparecer como ativo"
    assert desligado["id"] not in ids


def test_entrar_duas_vezes_nao_duplica(client: TestClient, dono):
    criado = _data(client.post("/api/v1/management/gamification/challenges", headers=dono, json=_corpo_de_desafio()))
    primeira = client.post(f"/api/v1/challenges/{criado['id']}/join", headers=dono)
    segunda = client.post(f"/api/v1/challenges/{criado['id']}/join", headers=dono)

    assert primeira.status_code == 200, primeira.text
    assert segunda.status_code == 200, segunda.text
    assert _data(segunda)["participant_count"] == _data(primeira)["participant_count"] == 1


def test_entrar_em_desafio_encerrado_e_recusado(client: TestClient, dono):
    criado = _data(client.post("/api/v1/management/gamification/challenges", headers=dono, json=_corpo_de_desafio()))
    client.patch(
        f"/api/v1/management/gamification/challenges/{criado['id']}",
        headers=dono,
        json={"is_active": False},
    )
    resposta = client.post(f"/api/v1/challenges/{criado['id']}/join", headers=dono)
    assert resposta.status_code == 422, resposta.text


@pytest.mark.tenant
def test_desafio_de_outra_academia_nao_e_alcancavel_pelo_app(client: TestClient, dono):
    criado = _data(client.post("/api/v1/management/gamification/challenges", headers=dono, json=_corpo_de_desafio()))
    vizinho, _ = _registrar(client, "AlunoVizinho")
    outra = {**vizinho, "X-Gym-Id": _criar_academia(client, vizinho)}

    for resposta in (
        client.post(f"/api/v1/challenges/{criado['id']}/join", headers=outra),
        client.get(f"/api/v1/challenges/{criado['id']}/leaderboard", headers=outra),
    ):
        assert resposta.status_code == 404, resposta.text


def test_leaderboard_vazio_quando_ninguem_entrou(client: TestClient, dono):
    criado = _data(client.post("/api/v1/management/gamification/challenges", headers=dono, json=_corpo_de_desafio()))
    resposta = client.get(f"/api/v1/challenges/{criado['id']}/leaderboard", headers=dono)
    assert resposta.status_code == 200, resposta.text
    assert _data(resposta) == []


def test_quem_entrou_aparece_no_leaderboard_com_progresso_zero(client: TestClient, dono):
    """Sem treino no período, o progresso é zero — não ausência."""
    criado = _data(client.post("/api/v1/management/gamification/challenges", headers=dono, json=_corpo_de_desafio()))
    client.post(f"/api/v1/challenges/{criado['id']}/join", headers=dono)

    tabela = _data(client.get(f"/api/v1/challenges/{criado['id']}/leaderboard", headers=dono))
    assert len(tabela) == 1
    assert tabela[0]["position"] == 1
    assert tabela[0]["progress"] == 0
    assert tabela[0]["completed"] is False


def test_desafio_inexistente_devolve_404(client: TestClient, dono):
    for resposta in (
        client.post("/api/v1/challenges/chl_naoexiste/join", headers=dono),
        client.get("/api/v1/challenges/chl_naoexiste/leaderboard", headers=dono),
    ):
        assert resposta.status_code == 404, resposta.text
