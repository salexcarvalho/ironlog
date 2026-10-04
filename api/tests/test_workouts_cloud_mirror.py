"""IronLog API — Workouts Cloud Mirror (`API_PLAN.md` §5.4).

A seção inteira estava por fazer: sete endpoints especificados, nenhum
existindo. Era a maior lacuna coerente entre a spec e o código.

O app é offline-first e grava por `POST /sync/push`; `GET /sync/pull` devolve
tudo de uma vez para reconciliar o banco local. Isso serve o app e mais ninguém:
ler uma ficha específica, paginar o histórico ou editar um template pela web não
tinha rota.

Estes testes são o contrato dos sete, incluindo o que a spec pede
explicitamente — paginação por cursor (`?cursor=xxx&limit=20`), filtro de
período no histórico (`?from=&to=`) e `204` no delete.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient

pytest.importorskip("sqlmodel")

from sqlmodel import Session, create_engine

from app.core.config import settings
from app.main import app
from app.models.workout import WorkoutSessionExerciseModel, WorkoutSessionModel

pytestmark = pytest.mark.contract


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def _data(response):
    body = response.json()
    return body["data"] if isinstance(body, dict) and "data" in body else body


def _registrar(client: TestClient, prefixo: str) -> tuple[dict[str, str], str]:
    email = f"{prefixo.lower()}-{uuid.uuid4().hex[:8]}@example.com"
    resposta = client.post(
        "/api/v1/auth/register",
        json={"name": prefixo, "email": email, "password": "securePassword123!"},
    )
    assert resposta.status_code in (200, 201), resposta.text
    dados = _data(resposta)
    return {"Authorization": f"Bearer {dados['tokens']['access_token']}"}, dados["user"]["id"]


@pytest.fixture(scope="module")
def dono(client: TestClient) -> dict[str, str]:
    headers, _ = _registrar(client, "WkDono")
    return headers


@pytest.fixture(scope="module")
def exercicio_id(client: TestClient, dono) -> str:
    itens = _data(client.get("/api/v1/exercises/", headers=dono))
    assert itens, "o catálogo global de exercícios está vazio"
    return itens[0]["id"]


def _criar_template(client: TestClient, headers: dict, exercicio_id: str, **overrides) -> dict:
    corpo = {
        "name": f"Ficha {uuid.uuid4().hex[:6]}",
        "description": "Push day",
        "exercises": [
            {"exercise_id": exercicio_id, "order_index": 0, "default_weight": 50, "default_reps": 12, "default_sets": 4}
        ],
    }
    corpo.update(overrides)
    resposta = client.post("/api/v1/workouts/templates", headers=headers, json=corpo)
    assert resposta.status_code == 201, resposta.text
    return _data(resposta)


# ── Templates: ciclo completo ──


def test_criar_template_devolve_201_e_os_exercicios(client: TestClient, dono, exercicio_id):
    criado = _criar_template(client, dono, exercicio_id)
    assert criado["id"].startswith("wt_")
    assert criado["exercises"][0]["exercise_id"] == exercicio_id
    assert criado["exercises"][0]["default_reps"] == 12


def test_ler_template_traz_os_exercicios_na_ordem(client: TestClient, dono, exercicio_id):
    criado = client.post(
        "/api/v1/workouts/templates",
        headers=dono,
        json={
            "name": f"Ordenada {uuid.uuid4().hex[:6]}",
            "exercises": [
                {"exercise_id": exercicio_id, "order_index": 2},
                {"exercise_id": exercicio_id, "order_index": 0},
                {"exercise_id": exercicio_id, "order_index": 1},
            ],
        },
    )
    assert criado.status_code == 201, criado.text
    template_id = _data(criado)["id"]

    lido = client.get(f"/api/v1/workouts/templates/{template_id}", headers=dono)
    assert lido.status_code == 200, lido.text
    assert [e["order_index"] for e in _data(lido)["exercises"]] == [0, 1, 2]


def test_patch_troca_o_conjunto_de_exercicios(client: TestClient, dono, exercicio_id):
    template = _criar_template(client, dono, exercicio_id)

    alterado = client.patch(
        f"/api/v1/workouts/templates/{template['id']}",
        headers=dono,
        json={"name": "Renomeada", "exercises": [{"exercise_id": exercicio_id, "order_index": 0, "default_reps": 8}]},
    )
    assert alterado.status_code == 200, alterado.text
    corpo = _data(alterado)
    assert corpo["name"] == "Renomeada"
    assert len(corpo["exercises"]) == 1
    assert corpo["exercises"][0]["default_reps"] == 8


def test_patch_sem_exercicios_preserva_os_atuais(client: TestClient, dono, exercicio_id):
    """`None` mantém; lista substitui. Sem isso, renomear apagaria a ficha."""
    template = _criar_template(client, dono, exercicio_id)

    alterado = client.patch(
        f"/api/v1/workouts/templates/{template['id']}",
        headers=dono,
        json={"name": "So o nome"},
    )
    assert alterado.status_code == 200, alterado.text
    assert len(_data(alterado)["exercises"]) == 1


def test_patch_com_lista_vazia_esvazia(client: TestClient, dono, exercicio_id):
    template = _criar_template(client, dono, exercicio_id)

    alterado = client.patch(
        f"/api/v1/workouts/templates/{template['id']}",
        headers=dono,
        json={"exercises": []},
    )
    assert alterado.status_code == 200, alterado.text
    assert _data(alterado)["exercises"] == []


def test_delete_devolve_204_e_some_da_leitura(client: TestClient, dono, exercicio_id):
    """§5.4 pede `204 No Content` — não 200 com corpo."""
    template = _criar_template(client, dono, exercicio_id)

    apagado = client.delete(f"/api/v1/workouts/templates/{template['id']}", headers=dono)
    assert apagado.status_code == 204, apagado.text
    assert not apagado.content

    assert client.get(f"/api/v1/workouts/templates/{template['id']}", headers=dono).status_code == 404


def test_delete_leva_os_exercicios_junto(client: TestClient, dono, exercicio_id):
    """Órfão em `workout_template_exercises` seria lixo com FK pendurada."""
    template = _criar_template(client, dono, exercicio_id)
    client.delete(f"/api/v1/workouts/templates/{template['id']}", headers=dono)

    engine = create_engine(settings.database_url_sync)
    with Session(engine) as db:
        from sqlmodel import select

        from app.models.workout import WorkoutTemplateExerciseModel

        restos = db.exec(
            select(WorkoutTemplateExerciseModel).where(WorkoutTemplateExerciseModel.template_id == template["id"])
        ).all()
    engine.dispose()
    assert restos == []


# ── Templates: isolamento ──


def test_template_de_outro_usuario_da_404(client: TestClient, dono, exercicio_id):
    template = _criar_template(client, dono, exercicio_id)
    estranho, _ = _registrar(client, "WkEstranho")

    assert client.get(f"/api/v1/workouts/templates/{template['id']}", headers=estranho).status_code == 404
    assert (
        client.patch(f"/api/v1/workouts/templates/{template['id']}", headers=estranho, json={"name": "X"}).status_code
        == 404
    )
    assert client.delete(f"/api/v1/workouts/templates/{template['id']}", headers=estranho).status_code == 404


def test_template_de_outro_nao_aparece_na_listagem(client: TestClient, dono, exercicio_id):
    template = _criar_template(client, dono, exercicio_id)
    estranho, _ = _registrar(client, "WkEstranho2")

    listagem = client.get("/api/v1/workouts/templates?limit=100", headers=estranho)
    assert listagem.status_code == 200, listagem.text
    assert not any(t["id"] == template["id"] for t in _data(listagem)["items"])


def test_catalogo_global_e_legivel_e_nao_editavel(client: TestClient, dono):
    """Ficha sem dono é o catálogo pronto: todos leem, ninguém edita pela API."""
    listagem = _data(client.get("/api/v1/workouts/templates?limit=100", headers=dono))["items"]
    globais = [t for t in listagem if t["user_id"] is None]
    if not globais:
        pytest.skip("nenhuma ficha global no catálogo desta base")

    alvo = globais[0]["id"]
    assert client.get(f"/api/v1/workouts/templates/{alvo}", headers=dono).status_code == 200
    assert client.patch(f"/api/v1/workouts/templates/{alvo}", headers=dono, json={"name": "X"}).status_code == 404
    assert client.delete(f"/api/v1/workouts/templates/{alvo}", headers=dono).status_code == 404


def test_rotas_exigem_autenticacao():
    """Cliente novo de propósito: a app autentica por cookie HTTP-only, e o
    `TestClient` do módulo guarda os cookies dos registros anteriores — reusá-lo
    aqui daria 200 e o teste passaria por acidente."""
    for metodo, caminho in (
        ("get", "/api/v1/workouts/templates"),
        ("post", "/api/v1/workouts/templates"),
        ("get", "/api/v1/workouts/templates/wt_qualquer"),
        ("patch", "/api/v1/workouts/templates/wt_qualquer"),
        ("delete", "/api/v1/workouts/templates/wt_qualquer"),
        ("get", "/api/v1/workouts/sessions"),
        ("get", "/api/v1/workouts/sessions/ws_qualquer"),
    ):
        kwargs = {"json": {}} if metodo in ("post", "patch") else {}
        with TestClient(app) as anonimo:
            resposta = getattr(anonimo, metodo)(caminho, **kwargs)
        assert resposta.status_code in (401, 403), f"{metodo.upper()} {caminho} -> {resposta.status_code}"


# ── Paginação ──


def test_cursor_percorre_tudo_sem_repetir_nem_pular(client: TestClient, exercicio_id):
    """`?cursor=xxx&limit=20` da §5.4. A prova é o conjunto, não a contagem."""
    paginador, _ = _registrar(client, "WkPaginador")
    esperados = {_criar_template(client, paginador, exercicio_id)["id"] for _ in range(7)}

    vistos: list[str] = []
    cursor = None
    for _ in range(10):
        url = "/api/v1/workouts/templates?limit=3" + (f"&cursor={cursor}" if cursor else "")
        pagina = _data(client.get(url, headers=paginador))
        vistos.extend(t["id"] for t in pagina["items"] if t["user_id"] is not None)
        cursor = pagina["next_cursor"]
        if not pagina["has_more"]:
            break
    else:
        pytest.fail("paginação não terminou")

    assert len(vistos) == len(set(vistos)), "a paginação repetiu itens"
    assert set(vistos) == esperados


def test_cursor_invalido_e_erro_e_nao_primeira_pagina(client: TestClient, dono):
    """Voltar ao começo faria um cliente paginando em laço nunca terminar."""
    resposta = client.get("/api/v1/workouts/templates?cursor=wt_naoexiste", headers=dono)
    assert resposta.status_code == 422, resposta.text


@pytest.mark.parametrize("limite", [0, 101, -1])
def test_limite_fora_da_faixa_e_recusado(client: TestClient, dono, limite: int):
    assert client.get(f"/api/v1/workouts/templates?limit={limite}", headers=dono).status_code == 422


# ── Sessões ──


@pytest.fixture(scope="module")
def historico(client: TestClient) -> dict:
    """Histórico gravado direto, como o `/sync/push` grava."""
    headers, user_id = _registrar(client, "WkHistorico")

    # O id do exercício sai do catálogo em vez de ser escrito à mão. O valor
    # fixo que estava aqui não existia, e passava só porque o SQLite não aplica
    # chave estrangeira por padrão — no Postgres do CI, as cinco inserções
    # morriam com ForeignKeyViolation e derrubavam 23 testes.
    catalogo = _data(client.get("/api/v1/exercises/", headers=headers))
    assert catalogo, "o catálogo precisa estar semeado"
    exercicio_do_catalogo = catalogo[0]["id"]

    base = datetime(2026, 3, 10, 8, 0)
    ids = []
    engine = create_engine(settings.database_url_sync)
    with Session(engine) as db:
        for dia in range(5):
            session_id = f"ws_{uuid.uuid4().hex[:10]}"
            ids.append(session_id)
            db.add(
                WorkoutSessionModel(
                    id=session_id,
                    user_id=user_id,
                    name=f"Treino {dia}",
                    started_at=base + timedelta(days=dia),
                    duration_minutes=60 + dia,
                    total_volume_kg=1000.0 + dia,
                )
            )

        # O SQLAlchemy agrupa os INSERT por tabela, então sem este flush os
        # exercícios saem antes das sessões e violam a FK de `session_id`. No
        # SQLite não aparecia: chave estrangeira não é aplicada por padrão.
        db.flush()

        for session_id in ids:
            db.add(
                WorkoutSessionExerciseModel(
                    id=f"wse_{uuid.uuid4().hex[:10]}",
                    session_id=session_id,
                    exercise_id=exercicio_do_catalogo,
                    weight_kg=60.0,
                    reps=10,
                    sets=3,
                    order_index=0,
                )
            )
        db.commit()
    engine.dispose()
    return {"headers": headers, "ids": ids, "base": base}


def test_listar_historico(client: TestClient, historico):
    listagem = client.get("/api/v1/workouts/sessions?limit=100", headers=historico["headers"])
    assert listagem.status_code == 200, listagem.text
    assert {s["id"] for s in _data(listagem)["items"]} == set(historico["ids"])


def test_filtro_de_periodo_recorta_o_historico(client: TestClient, historico):
    """`?from=&to=` da §5.4, com `to` inclusivo — o cliente manda data, não instante."""
    listagem = client.get(
        "/api/v1/workouts/sessions?from=2026-03-11&to=2026-03-13&limit=100",
        headers=historico["headers"],
    )
    assert listagem.status_code == 200, listagem.text
    dias = sorted(s["started_at"][:10] for s in _data(listagem)["items"])
    assert dias == ["2026-03-11", "2026-03-12", "2026-03-13"]


def test_periodo_invertido_e_recusado(client: TestClient, historico):
    resposta = client.get(
        "/api/v1/workouts/sessions?from=2026-03-14&to=2026-03-10",
        headers=historico["headers"],
    )
    assert resposta.status_code == 422, resposta.text


def test_detalhe_da_sessao_traz_os_exercicios(client: TestClient, historico):
    alvo = historico["ids"][0]
    resposta = client.get(f"/api/v1/workouts/sessions/{alvo}", headers=historico["headers"])
    assert resposta.status_code == 200, resposta.text
    corpo = _data(resposta)
    assert corpo["id"] == alvo
    assert corpo["exercises"][0]["reps"] == 10


def test_sessao_de_outro_usuario_da_404(client: TestClient, historico):
    estranho, _ = _registrar(client, "WkEstranho3")
    resposta = client.get(f"/api/v1/workouts/sessions/{historico['ids'][0]}", headers=estranho)
    assert resposta.status_code == 404, resposta.text


def test_historico_de_outro_nao_aparece_na_listagem(client: TestClient, historico):
    estranho, _ = _registrar(client, "WkEstranho4")
    listagem = client.get("/api/v1/workouts/sessions?limit=100", headers=estranho)
    assert listagem.status_code == 200, listagem.text
    assert _data(listagem)["items"] == []
