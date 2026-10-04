"""IronLog API — quem aparece no ranking da academia (`PDR.md` FR-093/FR-094).

FR-093: "Ranking social por academia é opt-in — usuário só aparece no ranking
após consentimento explícito". FR-094: "Ranking por período semanal/mensal".

A API tem o campo (`SocialPreferenceModel.ranking_opt_in`, padrão `False`) e a
consulta do ranking junta com ele. O que faltava era prova: os testes existentes
só exercitam o caminho de quem **aceitou** — ligam a preferência e conferem que
a resposta ecoa `true`. Nenhum mostrava um membro que nunca consentiu ficando
de fora, que é a garantia inteira do requisito.

Campo de consentimento que deixa de ser consultado não quebra teste nenhum: a
API continua respondendo 200, o ranking só fica maior. É o mesmo formato de
defeito que já apareceu neste projeto — declaração que não faz nada — e aqui
custaria exposição de dado de treino de quem nunca pediu para aparecer.

Marcadores `tenant` e `lgpd`.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

pytest.importorskip("sqlmodel")

from app.main import app

pytestmark = [pytest.mark.tenant, pytest.mark.lgpd]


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
    corpo = _data(resposta)
    return {"Authorization": f"Bearer {corpo['tokens']['access_token']}"}, corpo["user"]["id"]


def _matricular(user_id: str, gym_id: str) -> None:
    """Vira membro da academia.

    Não há rota para isso: `POST /management/gyms` cria a associação de quem
    cria, e nenhuma outra insere membro. Como o teste é sobre o ranking, e não
    sobre a matrícula, a linha vai direto no banco — mesmo caminho que outros
    testes usam para promover a superusuário.
    """
    from sqlmodel import Session, create_engine

    from app.core.config import settings
    from app.models.gym import GymMembershipModel

    engine = create_engine(settings.database_url_sync)
    with Session(engine) as db:
        db.add(
            GymMembershipModel(
                id=f"mb_{uuid.uuid4().hex[:12]}",
                user_id=user_id,
                gym_id=gym_id,
                role="staff",
            )
        )
        db.commit()
    engine.dispose()


def _treinar(client: TestClient, headers: dict[str, str], quantidade: int) -> None:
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
                    "duration_minutes": 40,
                    "total_volume_kg": 900.0 * (i + 1),
                    "exercises": [],
                },
            }
        )
    resposta = client.post(
        "/api/v1/sync/push",
        headers=headers,
        json={"operations": operacoes, "last_sync_at": None},
    )
    assert resposta.status_code == 200, resposta.text


def _consentir(client: TestClient, headers: dict[str, str], aceita: bool) -> None:
    resposta = client.put(
        "/api/v1/social/preferences",
        headers=headers,
        json={"ranking_opt_in": aceita, "share_opt_in": False},
    )
    assert resposta.status_code == 200, resposta.text


def _nomes_no_ranking(client: TestClient, headers: dict[str, str], periodo: str = "weekly") -> set[str]:
    resposta = client.get("/api/v1/social/leaderboard", headers=headers, params={"period": periodo})
    assert resposta.status_code == 200, resposta.text
    return {entrada["user_name"] for entrada in _data(resposta)["entries"]}


@pytest.fixture(scope="module")
def academia(client: TestClient) -> dict:
    """Uma academia com dois membros que treinam: um consente, o outro não."""
    dono_headers, dono_id = _registrar(client, "RankDono")
    gym = client.post(
        "/api/v1/management/gyms",
        headers=dono_headers,
        params={"name": "Academia do Ranking", "slug": f"ranking-{uuid.uuid4().hex[:8]}"},
    )
    assert gym.status_code == 200, gym.text
    gym_id = _data(gym)["id"]
    dono = {**dono_headers, "X-Gym-Id": gym_id}

    calado_headers, calado_id = _registrar(client, "RankCalado")
    _matricular(calado_id, gym_id)
    calado = {**calado_headers, "X-Gym-Id": gym_id}

    _treinar(client, dono, 3)
    _treinar(client, calado, 3)
    _consentir(client, dono, aceita=True)

    return {"dono": dono, "dono_id": dono_id, "calado": calado, "gym_id": gym_id}


def test_quem_nao_consentiu_nao_aparece(client: TestClient, academia):
    """O requisito inteiro: treinou, é membro, e mesmo assim fica fora."""
    nomes = _nomes_no_ranking(client, academia["dono"])
    assert "RankDono" in nomes, "quem consentiu tem de aparecer"
    assert "RankCalado" not in nomes, (
        "membro que nunca consentiu apareceu no ranking — o filtro de opt-in parou de ser aplicado"
    )


def test_consentimento_entra_em_vigor_e_pode_ser_retirado(client: TestClient, academia):
    _consentir(client, academia["calado"], aceita=True)
    assert "RankCalado" in _nomes_no_ranking(client, academia["dono"]), "consentiu e continuou fora do ranking"

    _consentir(client, academia["calado"], aceita=False)
    assert "RankCalado" not in _nomes_no_ranking(client, academia["dono"]), (
        "retirou o consentimento e continuou no ranking — LGPD exige que saia"
    )


def test_o_padrao_e_ficar_de_fora(client: TestClient, academia):
    """Ninguém entra no ranking por omissão: opt-in, não opt-out."""
    novo_headers, novo_id = _registrar(client, "RankNovato")
    _matricular(novo_id, academia["gym_id"])
    novo = {**novo_headers, "X-Gym-Id": academia["gym_id"]}
    _treinar(client, novo, 2)

    assert "RankNovato" not in _nomes_no_ranking(client, academia["dono"]), (
        "membro novo entrou no ranking sem nunca ter dito sim"
    )

    preferencias = client.get("/api/v1/social/preferences", headers=novo)
    assert preferencias.status_code == 200, preferencias.text
    assert _data(preferencias)["ranking_opt_in"] is False, "a preferência padrão deixou de ser `False`"


def test_so_existem_os_periodos_da_especificacao(client: TestClient, academia):
    """FR-094 fala em semanal e mensal; o resto não é período válido."""
    for periodo in ("weekly", "monthly"):
        resposta = client.get("/api/v1/social/leaderboard", headers=academia["dono"], params={"period": periodo})
        assert resposta.status_code == 200, resposta.text
        assert _data(resposta)["period"] == periodo

    for invalido in ("daily", "all_time", "anual"):
        resposta = client.get("/api/v1/social/leaderboard", headers=academia["dono"], params={"period": invalido})
        assert resposta.status_code == 422, f"`{invalido}` foi aceito como período: {resposta.text}"
