"""IronLog API — Prescrição e alunos (`API_PLAN.md` §8.3 e §8.4).

Cinco dos seis endpoints das duas seções não existiam. `GET
/professional/dashboard`, o sexto, já estava em `routers/consultations.py`.

**Quem é aluno** não foi inventado aqui: `get_professional_dashboard` já conta
`active_clients` como os `client_user_id` distintos de consultas com aquele
profissional cujo status normaliza para `confirmed`. A listagem de alunos usa a
mesma função (`raw_consultation_statuses`), para que o número no painel e a
lista não possam discordar — que é exatamente o defeito que esta auditoria
encontrou entre `exercise_count` e a listagem de exercícios.
"""

from __future__ import annotations

import uuid

import pytest
from fastapi.testclient import TestClient

pytest.importorskip("sqlmodel")

from app.main import app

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


def _criar_perfil(client: TestClient, headers: dict, nome: str) -> str:
    resposta = client.post(
        "/api/v1/marketplace/professionals/me",
        headers=headers,
        json={
            "display_name": nome,
            "headline": "Treinador",
            "bio": "Perfil usado nos testes de prescrição e acompanhamento.",
            "specialties": ["forca"],
            "service_modes": ["online"],
            "city": "Sao Paulo",
            "state": "SP",
            "session_price_brl": 180.0,
            "is_active": True,
        },
    )
    assert resposta.status_code == 200, resposta.text
    return _data(resposta)["id"]


def _abrir_consulta(client: TestClient, aluno_headers: dict, profile_id: str) -> str:
    resposta = client.post(
        "/api/v1/consultations",
        headers=aluno_headers,
        json={"professional_id": profile_id, "topic": "Acompanhamento"},
    )
    assert resposta.status_code in (200, 201), resposta.text
    return _data(resposta)["id"]


@pytest.fixture(scope="module")
def dupla(client: TestClient) -> dict:
    """Profissional com um aluno de verdade — via consulta confirmada."""
    prof_headers, prof_id = _registrar(client, "CoachProf")
    profile_id = _criar_perfil(client, prof_headers, "Coach de Teste")

    aluno_headers, aluno_id = _registrar(client, "CoachAluno")
    _abrir_consulta(client, aluno_headers, profile_id)

    return {
        "prof": prof_headers,
        "prof_id": prof_id,
        "profile_id": profile_id,
        "aluno": aluno_headers,
        "aluno_id": aluno_id,
    }


@pytest.fixture(scope="module")
def exercicio_id(client: TestClient, dupla) -> str:
    itens = _data(client.get("/api/v1/exercises/", headers=dupla["prof"]))
    assert itens
    return itens[0]["id"]


def _prescrever(client: TestClient, dupla, exercicio_id: str, **overrides):
    corpo = {
        "student_id": dupla["aluno_id"],
        "name": f"Treino A {uuid.uuid4().hex[:6]}",
        "notes": "Focar na excêntrica. 3s na descida.",
        "exercises": [
            {"exercise_id": exercicio_id, "order_index": 0, "target_sets": 4, "target_reps": 12},
        ],
    }
    corpo.update(overrides)
    return client.post(
        f"/api/v1/professionals/{dupla['profile_id']}/workouts",
        headers=dupla["prof"],
        json=corpo,
    )


# ── §8.3 — Prescrição ──


def test_profissional_prescreve_treino_para_o_aluno(client: TestClient, dupla, exercicio_id):
    resposta = _prescrever(client, dupla, exercicio_id)
    assert resposta.status_code == 201, resposta.text
    corpo = _data(resposta)
    assert corpo["student_user_id"] == dupla["aluno_id"]
    assert corpo["status"] == "assigned"
    assert corpo["progress_percent"] == 0
    assert corpo["exercises"][0]["target_reps"] == 12
    assert corpo["notes"].startswith("Focar")


def test_aluno_ve_o_treino_prescrito(client: TestClient, dupla, exercicio_id):
    prescrito = _data(_prescrever(client, dupla, exercicio_id))

    listagem = client.get("/api/v1/users/me/assigned-workouts", headers=dupla["aluno"])
    assert listagem.status_code == 200, listagem.text
    assert any(p["id"] == prescrito["id"] for p in _data(listagem))


def test_prescricao_para_quem_nao_e_aluno_da_404(client: TestClient, dupla, exercicio_id):
    """Sem consulta confirmada não há vínculo — e não há prescrição."""
    _, estranho_id = _registrar(client, "CoachEstranho")
    resposta = _prescrever(client, dupla, exercicio_id, student_id=estranho_id)
    assert resposta.status_code == 404, resposta.text


def test_prescrever_em_nome_de_outro_profissional_da_404(client: TestClient, dupla, exercicio_id):
    outro_headers, _ = _registrar(client, "CoachOutro")
    outro_profile = _criar_perfil(client, outro_headers, "Outro Coach")

    resposta = client.post(
        f"/api/v1/professionals/{outro_profile}/workouts",
        headers=dupla["prof"],
        json={"student_id": dupla["aluno_id"], "name": "Treino intruso", "exercises": []},
    )
    assert resposta.status_code == 404, resposta.text


def test_quem_nao_tem_perfil_profissional_nao_prescreve(client: TestClient, dupla):
    comum, _ = _registrar(client, "CoachSemPerfil")
    resposta = client.post(
        f"/api/v1/professionals/{dupla['profile_id']}/workouts",
        headers=comum,
        json={"student_id": dupla["aluno_id"], "name": "Treino", "exercises": []},
    )
    assert resposta.status_code == 404, resposta.text


def test_prescrever_para_si_mesmo_e_recusado(client: TestClient, dupla, exercicio_id):
    resposta = _prescrever(client, dupla, exercicio_id, student_id=dupla["prof_id"])
    assert resposta.status_code in (404, 422), resposta.text


def test_prescricao_de_outro_aluno_nao_aparece_na_minha_lista(client: TestClient, dupla, exercicio_id):
    prescrito = _data(_prescrever(client, dupla, exercicio_id))

    outro_aluno, _ = _registrar(client, "CoachAluno2")
    listagem = client.get("/api/v1/users/me/assigned-workouts", headers=outro_aluno)
    assert listagem.status_code == 200, listagem.text
    assert not any(p["id"] == prescrito["id"] for p in _data(listagem))


# ── §8.3 — Progresso ──


def test_aluno_reporta_progresso(client: TestClient, dupla, exercicio_id):
    prescrito = _data(_prescrever(client, dupla, exercicio_id))

    resposta = client.patch(
        f"/api/v1/users/me/assigned-workouts/{prescrito['id']}/progress",
        headers=dupla["aluno"],
        json={"status": "in_progress", "progress_percent": 40, "notes": "Ombro incomodou"},
    )
    assert resposta.status_code == 200, resposta.text
    corpo = _data(resposta)
    assert corpo["status"] == "in_progress"
    assert corpo["progress_percent"] == 40
    assert corpo["student_notes"] == "Ombro incomodou"
    assert corpo["completed_at"] is None


def test_cem_por_cento_sem_status_conclui(client: TestClient, dupla, exercicio_id):
    """Caso comum do app: mandar só o percentual. Sem isto a listagem do
    profissional mostraria 100% ainda como `assigned`."""
    prescrito = _data(_prescrever(client, dupla, exercicio_id))

    resposta = client.patch(
        f"/api/v1/users/me/assigned-workouts/{prescrito['id']}/progress",
        headers=dupla["aluno"],
        json={"progress_percent": 100},
    )
    assert resposta.status_code == 200, resposta.text
    corpo = _data(resposta)
    assert corpo["status"] == "completed"
    assert corpo["completed_at"] is not None


def test_concluir_pelo_status_forca_cem_por_cento(client: TestClient, dupla, exercicio_id):
    prescrito = _data(_prescrever(client, dupla, exercicio_id))

    resposta = client.patch(
        f"/api/v1/users/me/assigned-workouts/{prescrito['id']}/progress",
        headers=dupla["aluno"],
        json={"status": "completed"},
    )
    assert _data(resposta)["progress_percent"] == 100


def test_reabrir_limpa_a_data_de_conclusao(client: TestClient, dupla, exercicio_id):
    prescrito = _data(_prescrever(client, dupla, exercicio_id))
    client.patch(
        f"/api/v1/users/me/assigned-workouts/{prescrito['id']}/progress",
        headers=dupla["aluno"],
        json={"status": "completed"},
    )
    reaberto = client.patch(
        f"/api/v1/users/me/assigned-workouts/{prescrito['id']}/progress",
        headers=dupla["aluno"],
        json={"status": "in_progress", "progress_percent": 50},
    )
    assert _data(reaberto)["completed_at"] is None


def test_profissional_nao_reporta_progresso_pelo_aluno(client: TestClient, dupla, exercicio_id):
    """Quem prescreveu não é quem executa."""
    prescrito = _data(_prescrever(client, dupla, exercicio_id))

    resposta = client.patch(
        f"/api/v1/users/me/assigned-workouts/{prescrito['id']}/progress",
        headers=dupla["prof"],
        json={"progress_percent": 100},
    )
    assert resposta.status_code == 404, resposta.text


@pytest.mark.parametrize("invalido", ["done", "cancelado", "", "COMPLETED;drop"])
def test_status_invalido_e_recusado(client: TestClient, dupla, exercicio_id, invalido: str):
    prescrito = _data(_prescrever(client, dupla, exercicio_id))
    resposta = client.patch(
        f"/api/v1/users/me/assigned-workouts/{prescrito['id']}/progress",
        headers=dupla["aluno"],
        json={"status": invalido},
    )
    assert resposta.status_code == 422, resposta.text


@pytest.mark.parametrize("percentual", [-1, 101, 999])
def test_percentual_fora_da_faixa_e_recusado(client: TestClient, dupla, exercicio_id, percentual: int):
    prescrito = _data(_prescrever(client, dupla, exercicio_id))
    resposta = client.patch(
        f"/api/v1/users/me/assigned-workouts/{prescrito['id']}/progress",
        headers=dupla["aluno"],
        json={"progress_percent": percentual},
    )
    assert resposta.status_code == 422, resposta.text


def test_filtro_de_status_na_listagem_do_aluno(client: TestClient, dupla, exercicio_id):
    prescrito = _data(_prescrever(client, dupla, exercicio_id))
    client.patch(
        f"/api/v1/users/me/assigned-workouts/{prescrito['id']}/progress",
        headers=dupla["aluno"],
        json={"status": "completed"},
    )

    concluidos = client.get("/api/v1/users/me/assigned-workouts?status=completed", headers=dupla["aluno"])
    assert concluidos.status_code == 200, concluidos.text
    assert all(p["status"] == "completed" for p in _data(concluidos))
    assert any(p["id"] == prescrito["id"] for p in _data(concluidos))


def test_filtro_de_status_invalido_e_recusado(client: TestClient, dupla):
    resposta = client.get("/api/v1/users/me/assigned-workouts?status=qualquer", headers=dupla["aluno"])
    assert resposta.status_code == 422, resposta.text


# ── §8.4 — Alunos ──


def test_listagem_de_alunos_traz_o_aluno_vinculado(client: TestClient, dupla):
    resposta = client.get("/api/v1/professional/students", headers=dupla["prof"])
    assert resposta.status_code == 200, resposta.text
    alunos = _data(resposta)
    alvo = next((a for a in alunos if a["user_id"] == dupla["aluno_id"]), None)
    assert alvo is not None
    assert alvo["name"]


def test_listagem_de_alunos_nao_expoe_email(client: TestClient, dupla):
    """O profissional não precisa do e-mail para acompanhar treino."""
    alunos = _data(client.get("/api/v1/professional/students", headers=dupla["prof"]))
    assert alunos
    for aluno in alunos:
        assert "email" not in aluno


def test_listagem_de_alunos_bate_com_o_painel(client: TestClient, dupla):
    """A mesma definição nos dois lugares — o painel e a lista não podem divergir."""
    painel = _data(client.get("/api/v1/professional/dashboard", headers=dupla["prof"]))
    alunos = _data(client.get("/api/v1/professional/students", headers=dupla["prof"]))
    assert painel["active_clients"] == len(alunos)


def test_quem_nao_tem_perfil_nao_lista_alunos(client: TestClient):
    comum, _ = _registrar(client, "CoachSemPerfil2")
    assert client.get("/api/v1/professional/students", headers=comum).status_code == 404


def test_progresso_do_aluno_traz_as_prescricoes(client: TestClient, dupla, exercicio_id):
    prescrito = _data(_prescrever(client, dupla, exercicio_id))

    resposta = client.get(
        f"/api/v1/professional/students/{dupla['aluno_id']}/progress",
        headers=dupla["prof"],
    )
    assert resposta.status_code == 200, resposta.text
    corpo = _data(resposta)
    assert corpo["student_user_id"] == dupla["aluno_id"]
    assert any(p["id"] == prescrito["id"] for p in corpo["assigned_workouts"])
    assert "total_sessions" in corpo


def test_progresso_de_quem_nao_e_aluno_da_404(client: TestClient, dupla):
    _, estranho_id = _registrar(client, "CoachEstranho2")
    resposta = client.get(
        f"/api/v1/professional/students/{estranho_id}/progress",
        headers=dupla["prof"],
    )
    assert resposta.status_code == 404, resposta.text


def test_outro_profissional_nao_le_o_progresso_do_meu_aluno(client: TestClient, dupla):
    outro_headers, _ = _registrar(client, "CoachOutro2")
    _criar_perfil(client, outro_headers, "Outro Coach 2")

    resposta = client.get(
        f"/api/v1/professional/students/{dupla['aluno_id']}/progress",
        headers=outro_headers,
    )
    assert resposta.status_code == 404, resposta.text


def test_rotas_exigem_autenticacao():
    """Cliente novo: a app autentica por cookie e o do módulo guarda os anteriores."""
    with TestClient(app) as anonimo:
        assert anonimo.get("/api/v1/professional/students").status_code in (401, 403)
        assert anonimo.get("/api/v1/professional/students/usr_x/progress").status_code in (401, 403)
        assert anonimo.get("/api/v1/users/me/assigned-workouts").status_code in (401, 403)
        assert anonimo.post("/api/v1/professionals/pp_x/workouts", json={}).status_code in (401, 403, 422)
        assert anonimo.patch("/api/v1/users/me/assigned-workouts/aw_x/progress", json={}).status_code in (401, 403)
