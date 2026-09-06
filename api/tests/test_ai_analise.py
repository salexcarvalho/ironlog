"""IronLog API — Análise de treino (`API_PLAN.md` §9.1, §9.2, §9.3).

Três das sete rotas de §9. Nenhuma existia.

A spec pede XGBoost, Isolation Forest e um LLM. Nada disso existe no projeto, e
as respostas saem de regra sobre o histórico do próprio usuário. Estes testes
fixam a regra — que é o que torna essa escolha auditável: a mesma entrada dá a
mesma saída, e dá para conferir o número.

O que está travado aqui:

- sem histórico, a sugestão **não** aumenta carga;
- com repetições abaixo de 8, sobe repetição e não peso;
- três sessões firmes na mesma carga sobem uma anilha;
- `method` diz `"Epley"`, sem menção a ML que não roda;
- `user_id` de outra pessoa em `detect-plateau` é recusado;
- o agregado de "usuários parecidos" só sai com massa suficiente.

Marcador `contract`: é sobre o contrato de resposta que a spec fixa.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient

pytest.importorskip("sqlmodel")

from sqlmodel import Session, create_engine

from app.core.config import settings
from app.core.datetime_utils import utc_now_naive
from app.main import app
from app.models.user_streak import UserStreakModel
from app.models.workout import WorkoutSessionExerciseModel, WorkoutSessionModel

pytestmark = pytest.mark.contract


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


@pytest.fixture(scope="module")
def exercicio_id(client: TestClient) -> str:
    """Id vindo do catálogo semeado, não escrito à mão.

    Id inventado passa no SQLite, que não aplica chave estrangeira por padrão, e
    morre no Postgres do CI.
    """
    headers, _ = _registrar(client, "CatalogoIA")
    catalogo = _data(client.get("/api/v1/exercises/", headers=headers))
    assert catalogo, "o catálogo precisa estar semeado"
    return catalogo[0]["id"]


def _gravar_sessoes(user_id: str, exercise_id: str, cargas: list[tuple[int, float, int]]) -> None:
    """(dias atrás, peso, repetições) → sessões encerradas no histórico.

    Grava direto, como o `/sync/push` grava, porque o que está sob teste é a
    leitura do histórico e não o caminho de escrita.
    """
    engine = create_engine(settings.database_url_sync)
    with Session(engine) as db:
        for dias, peso, reps in cargas:
            quando = utc_now_naive() - timedelta(days=dias)
            sessao = WorkoutSessionModel(
                id=f"ws_{uuid.uuid4().hex[:12]}",
                user_id=user_id,
                name="Treino",
                started_at=quando,
                finished_at=quando + timedelta(minutes=50),
                duration_minutes=50,
                total_volume_kg=peso * reps,
            )
            db.add(sessao)
            db.flush()
            db.add(
                WorkoutSessionExerciseModel(
                    id=f"wse_{uuid.uuid4().hex[:12]}",
                    session_id=sessao.id,
                    exercise_id=exercise_id,
                    weight_kg=peso,
                    reps=reps,
                    sets=3,
                    order_index=0,
                )
            )
        db.commit()


# ── §9.1 ──


def test_sem_historico_a_sugestao_nao_aumenta_carga(client: TestClient, exercicio_id):
    """Sugerir aumento a quem o servidor nunca viu treinar é chute com cara de recomendação."""
    headers, _ = _registrar(client, "IaSemHistorico")

    resposta = client.post(
        "/api/v1/ai/suggest-progression",
        headers=headers,
        json={"exercise_id": exercicio_id, "current_weight": 60, "current_reps": 10, "current_sets": 3},
    )
    assert resposta.status_code == 200, resposta.text
    dados = _data(resposta)

    assert dados["suggestion"]["recommended_weight"] == 60
    assert dados["suggestion"]["confidence"] <= 0.4, "confiança alta sem histórico nenhum"
    assert "histórico" in dados["suggestion"]["reasoning"].lower()


def test_repeticoes_baixas_sobem_repeticao_e_nao_peso(client: TestClient, exercicio_id):
    """Subir carga de quem ainda não fecha a série é como se lesiona."""
    headers, user_id = _registrar(client, "IaRepBaixa")
    _gravar_sessoes(user_id, exercicio_id, [(2, 80.0, 6), (5, 80.0, 6), (8, 80.0, 6)])

    dados = _data(
        client.post(
            "/api/v1/ai/suggest-progression",
            headers=headers,
            json={"exercise_id": exercicio_id, "current_weight": 80, "current_reps": 6},
        )
    )
    assert dados["suggestion"]["recommended_weight"] == 80
    assert dados["suggestion"]["recommended_reps"] == 7


def test_tres_sessoes_firmes_sobem_uma_anilha(client: TestClient, exercicio_id):
    headers, user_id = _registrar(client, "IaFirme")
    _gravar_sessoes(user_id, exercicio_id, [(2, 55.0, 12), (5, 55.0, 12), (8, 55.0, 12)])

    dados = _data(
        client.post(
            "/api/v1/ai/suggest-progression",
            headers=headers,
            json={"exercise_id": exercicio_id, "current_weight": 55, "current_reps": 12},
        )
    )
    assert dados["suggestion"]["recommended_weight"] == 57.5
    assert dados["suggestion"]["risk_level"] == "low"
    assert "55" in dados["suggestion"]["reasoning"]


def test_muito_tempo_parado_segura_o_aumento(client: TestClient, exercicio_id):
    """Voltar depois de um mês subindo carga é o caminho curto para a lesão."""
    headers, user_id = _registrar(client, "IaParado")
    _gravar_sessoes(user_id, exercicio_id, [(30, 55.0, 12), (34, 55.0, 12), (38, 55.0, 12)])

    dados = _data(
        client.post(
            "/api/v1/ai/suggest-progression",
            headers=headers,
            json={"exercise_id": exercicio_id, "current_weight": 55, "current_reps": 12},
        )
    )
    assert dados["suggestion"]["risk_level"] == "high"
    assert dados["suggestion"]["recommended_weight"] == 55, "subiu carga depois de 30 dias parado"


def test_o_metodo_nao_menciona_ml_que_nao_roda(client: TestClient, exercicio_id):
    """A spec escreve "Epley + ML adjustment". Não há ML no projeto."""
    headers, _ = _registrar(client, "IaMetodo")

    dados = _data(
        client.post(
            "/api/v1/ai/suggest-progression",
            headers=headers,
            json={"exercise_id": exercicio_id, "current_weight": 60, "current_reps": 10},
        )
    )
    metodo = dados["estimated_1rm"]["method"]
    assert metodo == "Epley", metodo
    assert "ML" not in metodo


def test_1rm_segue_a_formula_de_epley(client: TestClient, exercicio_id):
    """60 × (1 + 10/30) = 80.0. Número conferível, não caixa-preta."""
    headers, _ = _registrar(client, "IaEpley")

    dados = _data(
        client.post(
            "/api/v1/ai/suggest-progression",
            headers=headers,
            json={"exercise_id": exercicio_id, "current_weight": 60, "current_reps": 10},
        )
    )
    assert dados["estimated_1rm"]["current"] == 80.0


def test_agregado_de_pares_nao_sai_sem_massa(client: TestClient, exercicio_id):
    """Média de duas pessoas identifica as duas pessoas."""
    headers, _ = _registrar(client, "IaPares")

    dados = _data(
        client.post(
            "/api/v1/ai/suggest-progression",
            headers=headers,
            json={"exercise_id": exercicio_id, "current_weight": 60, "current_reps": 10},
        )
    )
    similares = dados["similar_users_progression"]
    if similares["count"] == 0:
        assert similares["avg_weekly_progress"] is None
    else:
        assert similares["count"] >= 5, "agregado saiu com menos gente que o piso"


def test_exercicio_inexistente_e_recusado(client: TestClient):
    headers, _ = _registrar(client, "IaExInexistente")
    resposta = client.post(
        "/api/v1/ai/suggest-progression",
        headers=headers,
        json={"exercise_id": "ex_naoexiste", "current_weight": 60, "current_reps": 10},
    )
    assert resposta.status_code == 422, resposta.text


# ── §9.2 ──


def test_pouco_historico_nao_declara_plato(client: TestClient, exercicio_id):
    """Duas sessões não dizem nada sobre estagnação."""
    headers, user_id = _registrar(client, "IaPoucoPlato")
    _gravar_sessoes(user_id, exercicio_id, [(3, 70.0, 10), (6, 70.0, 10)])

    dados = _data(
        client.post(
            "/api/v1/ai/detect-plateau",
            headers=headers,
            json={"exercise_id": exercicio_id, "period_days": 30},
        )
    )
    assert dados["is_plateau"] is False
    assert dados["severity"] == "none"
    assert dados["suggestions"] == []


def test_carga_parada_ha_tres_semanas_e_plato(client: TestClient, exercicio_id):
    headers, user_id = _registrar(client, "IaPlato")
    _gravar_sessoes(user_id, exercicio_id, [(2, 58.0, 10), (10, 58.0, 10), (21, 58.0, 10)])

    dados = _data(
        client.post(
            "/api/v1/ai/detect-plateau",
            headers=headers,
            json={"exercise_id": exercicio_id, "period_days": 30},
        )
    )
    assert dados["is_plateau"] is True
    assert dados["plateau_duration_days"] >= 21
    assert dados["severity"] == "moderate"
    assert {s["type"] for s in dados["suggestions"]} >= {"deload", "variation"}
    assert "58" in dados["analysis"]


def test_carga_subindo_nao_e_plato(client: TestClient, exercicio_id):
    headers, user_id = _registrar(client, "IaSubindo")
    _gravar_sessoes(user_id, exercicio_id, [(2, 70.0, 10), (10, 65.0, 10), (20, 60.0, 10)])

    dados = _data(
        client.post(
            "/api/v1/ai/detect-plateau",
            headers=headers,
            json={"exercise_id": exercicio_id, "period_days": 30},
        )
    )
    assert dados["is_plateau"] is False, "recorde de dois dias atrás não é estagnação"


def test_user_id_de_outra_pessoa_e_recusado(client: TestClient, exercicio_id):
    """A spec põe `user_id` no corpo. Aceitá-lo abriria o histórico alheio."""
    headers, _ = _registrar(client, "IaBisbilhoteiro")
    _, alvo_id = _registrar(client, "IaAlvo")

    resposta = client.post(
        "/api/v1/ai/detect-plateau",
        headers=headers,
        json={"exercise_id": exercicio_id, "period_days": 30, "user_id": alvo_id},
    )
    assert resposta.status_code == 403, resposta.text


def test_o_proprio_user_id_e_aceito(client: TestClient, exercicio_id):
    """Recusar o próprio id quebraria o contrato da spec sem ganhar nada."""
    headers, user_id = _registrar(client, "IaProprio")

    resposta = client.post(
        "/api/v1/ai/detect-plateau",
        headers=headers,
        json={"exercise_id": exercicio_id, "period_days": 30, "user_id": user_id},
    )
    assert resposta.status_code == 200, resposta.text


# ── §9.3 ──


def test_insights_da_semana_respondem_o_contrato(client: TestClient, exercicio_id):
    headers, user_id = _registrar(client, "IaSemana")
    _gravar_sessoes(user_id, exercicio_id, [(0, 60.0, 10), (1, 60.0, 10)])

    resposta = client.get("/api/v1/ai/weekly-insights", headers=headers)
    assert resposta.status_code == 200, resposta.text
    dados = _data(resposta)

    assert dados["week"].startswith(str(datetime.now().isocalendar().year))
    assert "-W" in dados["week"]
    resumo = dados["weekly_summary"]
    assert resumo["total_workouts"] >= 1
    assert 0.0 <= resumo["balance_score"] <= 1.0
    assert isinstance(resumo["muscle_groups_hit"], list)


def test_semana_sem_treino_responde_sem_quebrar(client: TestClient):
    """Usuário novo é o caso mais comum, e o que mais estoura divisão por zero."""
    headers, _ = _registrar(client, "IaSemanaVazia")

    resposta = client.get("/api/v1/ai/weekly-insights", headers=headers)
    assert resposta.status_code == 200, resposta.text
    resumo = _data(resposta)["weekly_summary"]
    assert resumo["total_workouts"] == 0
    assert resumo["total_volume_kg"] == 0
    assert resumo["avg_duration_minutes"] == 0
    assert resumo["balance_score"] == 0.0


def test_sequencia_em_risco_vira_insight(client: TestClient, exercicio_id):
    """Este caminho nunca tinha rodado: os outros testes não têm sequência ativa.

    A primeira versão fazia `last_workout_date.date()`, mas o campo já é `date`
    — estourava com `AttributeError` na primeira pessoa com sequência viva. O
    mypy pegou; os 18 testes anteriores não, porque nenhum chegava aqui.
    """
    headers, user_id = _registrar(client, "IaSequencia")

    engine = create_engine(settings.database_url_sync)
    with Session(engine) as db:
        db.add(
            UserStreakModel(
                id=f"st_{uuid.uuid4().hex[:12]}",
                user_id=user_id,
                current_streak=7,
                longest_streak=9,
                last_workout_date=(utc_now_naive() - timedelta(days=1)).date(),
            )
        )
        db.commit()

    resposta = client.get("/api/v1/ai/weekly-insights", headers=headers)
    assert resposta.status_code == 200, resposta.text

    avisos = [i for i in _data(resposta)["insights"] if i["category"] == "consistency"]
    assert avisos, "sequência de 7 dias sem treino ontem não gerou aviso"
    assert avisos[0]["data_points"]["current_streak"] == 7


@pytest.mark.parametrize(
    ("metodo", "caminho"),
    [
        ("post", "/api/v1/ai/suggest-progression"),
        ("post", "/api/v1/ai/detect-plateau"),
        ("get", "/api/v1/ai/weekly-insights"),
    ],
)
def test_as_tres_rotas_exigem_credencial(metodo, caminho):
    with TestClient(app) as anonimo:
        kwargs = {"json": {}} if metodo == "post" else {}
        resposta = getattr(anonimo, metodo)(caminho, **kwargs)
    assert resposta.status_code in (401, 403), f"{metodo.upper()} {caminho} -> {resposta.status_code}"
