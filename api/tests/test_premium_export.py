"""IronLog API — Exportação de dados premium (`API_PLAN.md` §6.1).

Os três endpoints da seção — pedir, consultar status, baixar — não existiam.

O fluxo especificado é assíncrono, e é esse contrato que está implementado. A
geração acontece na própria requisição: o Celery do projeto só tem a task de
ping, e um worker que ninguém sobe deixaria todo pedido em `processing` eterno.
O cliente que faz polling recebe `completed` já na primeira consulta, e o
contrato de três passos continua valendo.

A spec prevê `csv` e `pdf`. PDF no servidor exige uma dependência que o projeto
não tem — o PDF que existe hoje é gerado no app (`pdf_export_service.dart`) —
então o pedido é recusado com 501 em vez de aceito e abandonado.
"""

from __future__ import annotations

import csv
import io
import uuid
from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient

pytest.importorskip("sqlmodel")

from sqlmodel import Session, create_engine, select

from app.core.config import settings
from app.core.datetime_utils import utc_now_naive
from app.main import app
from app.models.data_export import DataExportModel
from app.models.exercise import ExerciseModel
from app.models.user import UserModel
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


def _tornar_premium(user_id: str) -> None:
    engine = create_engine(settings.database_url_sync)
    with Session(engine) as db:
        usuario = db.exec(select(UserModel).where(UserModel.id == user_id)).one()
        usuario.is_premium = True
        usuario.premium_expires_at = utc_now_naive() + timedelta(days=30)
        db.add(usuario)
        db.commit()
    engine.dispose()


def _gravar_historico(user_id: str, dias: int = 3) -> list[str]:
    """Escreve direto no banco, como o `/sync/push` escreve.

    Duas armadilhas aqui só aparecem em Postgres, e o SQLite do
    desenvolvimento não mostra nenhuma das duas: chave estrangeira não é
    aplicada por padrão, então `exercise_id` inventado passava; e como o
    SQLAlchemy agrupa os INSERT por tabela, os exercícios saíam antes das
    sessões e violavam a FK de `session_id`. Daí o `flush` no meio e o id vindo
    do catálogo.
    """
    base = datetime(2026, 5, 10, 7, 0)
    ids = []
    engine = create_engine(settings.database_url_sync)
    with Session(engine) as db:
        exercicio = db.exec(select(ExerciseModel.id).limit(1)).one()

        for dia in range(dias):
            session_id = f"ws_{uuid.uuid4().hex[:10]}"
            ids.append(session_id)
            db.add(
                WorkoutSessionModel(
                    id=session_id,
                    user_id=user_id,
                    name=f"Treino {dia}",
                    started_at=base + timedelta(days=dia),
                    duration_minutes=55 + dia,
                    total_volume_kg=900.0 + dia,
                )
            )
        db.flush()

        for session_id in ids:
            for ordem in range(2):
                db.add(
                    WorkoutSessionExerciseModel(
                        id=f"wse_{uuid.uuid4().hex[:10]}",
                        session_id=session_id,
                        exercise_id=exercicio,
                        weight_kg=60.0 + ordem,
                        reps=10,
                        sets=3,
                        order_index=ordem,
                    )
                )
        db.commit()
    engine.dispose()
    return ids


@pytest.fixture(scope="module")
def premium(client: TestClient) -> dict:
    headers, user_id = _registrar(client, "ExpPremium")
    _tornar_premium(user_id)
    ids = _gravar_historico(user_id)
    return {"headers": headers, "id": user_id, "sessoes": ids}


def _pedir(client: TestClient, headers: dict, **corpo):
    payload = {"format": "csv"}
    payload.update(corpo)
    return client.post("/api/v1/premium/export", headers=headers, json=payload)


# ── Fluxo dos três passos ──


def test_pedido_devolve_export_id_e_status(client: TestClient, premium):
    resposta = _pedir(client, premium["headers"])
    assert resposta.status_code == 200, resposta.text
    corpo = _data(resposta)
    assert corpo["export_id"].startswith("exp_")
    assert corpo["status"] == "completed"
    assert corpo["row_count"] == 6  # 3 sessões × 2 exercícios


def test_consulta_de_status_devolve_o_mesmo_pedido(client: TestClient, premium):
    export_id = _data(_pedir(client, premium["headers"]))["export_id"]

    status_resp = client.get(f"/api/v1/premium/export/{export_id}/status", headers=premium["headers"])
    assert status_resp.status_code == 200, status_resp.text
    assert _data(status_resp)["export_id"] == export_id
    assert _data(status_resp)["status"] == "completed"


def test_download_devolve_csv_com_o_historico(client: TestClient, premium):
    export_id = _data(_pedir(client, premium["headers"]))["export_id"]

    baixado = client.get(f"/api/v1/premium/export/{export_id}/download", headers=premium["headers"])
    assert baixado.status_code == 200, baixado.text
    assert baixado.headers["content-type"].startswith("text/csv")
    assert "attachment" in baixado.headers["content-disposition"]

    linhas = list(csv.DictReader(io.StringIO(baixado.text)))
    assert len(linhas) == 6
    assert {linha["session_id"] for linha in linhas} == set(premium["sessoes"])
    assert linhas[0]["reps"] == "10"


# ── Filtro de período ──


def test_periodo_recorta_a_exportacao(client: TestClient, premium):
    resposta = _pedir(client, premium["headers"], **{"from": "2026-05-11", "to": "2026-05-11"})
    assert resposta.status_code == 200, resposta.text
    export_id = _data(resposta)["export_id"]

    baixado = client.get(f"/api/v1/premium/export/{export_id}/download", headers=premium["headers"])
    linhas = list(csv.DictReader(io.StringIO(baixado.text)))
    assert {linha["started_at"][:10] for linha in linhas} == {"2026-05-11"}


def test_to_e_inclusivo(client: TestClient, premium):
    """O cliente manda data, não instante — o dia do `to` entra inteiro."""
    resposta = _pedir(client, premium["headers"], **{"from": "2026-05-10", "to": "2026-05-12"})
    export_id = _data(resposta)["export_id"]
    baixado = client.get(f"/api/v1/premium/export/{export_id}/download", headers=premium["headers"])
    assert len(list(csv.DictReader(io.StringIO(baixado.text)))) == 6


def test_periodo_invertido_e_recusado(client: TestClient, premium):
    resposta = _pedir(client, premium["headers"], **{"from": "2026-05-20", "to": "2026-05-10"})
    assert resposta.status_code == 422, resposta.text


def test_periodo_sem_treino_gera_csv_so_com_cabecalho(client: TestClient, premium):
    resposta = _pedir(client, premium["headers"], **{"from": "2020-01-01", "to": "2020-01-31"})
    export_id = _data(resposta)["export_id"]
    assert _data(resposta)["row_count"] == 0

    baixado = client.get(f"/api/v1/premium/export/{export_id}/download", headers=premium["headers"])
    assert baixado.status_code == 200
    assert list(csv.DictReader(io.StringIO(baixado.text))) == []
    assert "session_id" in baixado.text


def test_sessao_sem_exercicio_nao_some_da_exportacao(client: TestClient):
    """Histórico é histórico: sessão vazia continua sendo um treino registrado."""
    headers, user_id = _registrar(client, "ExpVazia")
    _tornar_premium(user_id)
    engine = create_engine(settings.database_url_sync)
    with Session(engine) as db:
        db.add(
            WorkoutSessionModel(
                id=f"ws_{uuid.uuid4().hex[:10]}",
                user_id=user_id,
                name="Treino sem exercicio",
                started_at=datetime(2026, 6, 1, 9, 0),
            )
        )
        db.commit()
    engine.dispose()

    resposta = _pedir(client, headers)
    assert _data(resposta)["row_count"] == 1
    export_id = _data(resposta)["export_id"]
    baixado = client.get(f"/api/v1/premium/export/{export_id}/download", headers=headers)
    linhas = list(csv.DictReader(io.StringIO(baixado.text)))
    assert linhas[0]["session_name"] == "Treino sem exercicio"
    assert linhas[0]["exercise_id"] == ""


# ── Formato ──


def test_pdf_e_recusado_com_501_e_nao_fica_processando(client: TestClient, premium):
    """Aceitar e abandonar seria pior: o cliente ficaria em polling para sempre."""
    resposta = _pedir(client, premium["headers"], format="pdf")
    assert resposta.status_code == 501, resposta.text
    assert "csv" in resposta.text.lower()


@pytest.mark.parametrize("formato", ["xlsx", "json", "", "CSV;drop"])
def test_formato_fora_da_spec_e_recusado(client: TestClient, premium, formato: str):
    resposta = _pedir(client, premium["headers"], format=formato)
    assert resposta.status_code == 422, resposta.text


def test_formato_aceita_maiuscula(client: TestClient, premium):
    assert _pedir(client, premium["headers"], format="CSV").status_code == 200


# ── Acesso ──


def test_usuario_sem_premium_nao_exporta(client: TestClient):
    comum, _ = _registrar(client, "ExpComum")
    resposta = _pedir(client, comum)
    assert resposta.status_code in (402, 403), resposta.text


def test_export_de_outro_usuario_da_404(client: TestClient, premium):
    export_id = _data(_pedir(client, premium["headers"]))["export_id"]

    outro, outro_id = _registrar(client, "ExpOutro")
    _tornar_premium(outro_id)

    assert client.get(f"/api/v1/premium/export/{export_id}/status", headers=outro).status_code == 404
    assert client.get(f"/api/v1/premium/export/{export_id}/download", headers=outro).status_code == 404


def test_rotas_exigem_autenticacao():
    """Cliente novo: a app autentica por cookie e o do módulo guarda os anteriores."""
    with TestClient(app) as anonimo:
        assert anonimo.post("/api/v1/premium/export", json={"format": "csv"}).status_code in (401, 403)
        assert anonimo.get("/api/v1/premium/export/exp_x/status").status_code in (401, 403)
        assert anonimo.get("/api/v1/premium/export/exp_x/download").status_code in (401, 403)


# ── Ciclo de vida ──


def test_download_de_export_expirado_devolve_410(client: TestClient, premium):
    """A exportação é uma cópia do histórico; não fica disponível para sempre."""
    export_id = _data(_pedir(client, premium["headers"]))["export_id"]

    engine = create_engine(settings.database_url_sync)
    with Session(engine) as db:
        export = db.exec(select(DataExportModel).where(DataExportModel.id == export_id)).one()
        export.expires_at = utc_now_naive() - timedelta(minutes=1)
        db.add(export)
        db.commit()
    engine.dispose()

    baixado = client.get(f"/api/v1/premium/export/{export_id}/download", headers=premium["headers"])
    assert baixado.status_code == 410, baixado.text


def test_download_de_export_nao_concluido_devolve_409(client: TestClient, premium):
    export_id = _data(_pedir(client, premium["headers"]))["export_id"]

    engine = create_engine(settings.database_url_sync)
    with Session(engine) as db:
        export = db.exec(select(DataExportModel).where(DataExportModel.id == export_id)).one()
        export.status = "processing"
        export.content = None
        db.add(export)
        db.commit()
    engine.dispose()

    baixado = client.get(f"/api/v1/premium/export/{export_id}/download", headers=premium["headers"])
    assert baixado.status_code == 409, baixado.text


def test_export_inexistente_da_404(client: TestClient, premium):
    assert client.get("/api/v1/premium/export/exp_naoexiste/status", headers=premium["headers"]).status_code == 404
