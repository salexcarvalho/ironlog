"""IronLog API — Status de consulta: normalização em uma direção só.

`ConsultationModel.status` guarda o valor cru, e existem apelidos históricos
(`active`, `accepted`, `in_progress`, `requested`, `new`, `done`, `closed`,
`canceled`, `declined`). A API normaliza o valor **na resposta** — e comparava a
coluna **crua** na consulta. Onze comparações diretas, cada uma com a própria
lista de apelidos escrita à mão, todas incompletas.

O sintoma é contraditório dentro da mesma tela: a listagem mostra `completed`,
o filtro `status=completed` não devolve a linha, porque no banco está `done`.

Havia ainda duas cópias idênticas do normalizador, em `routers/consultations.py`
e `routers/management.py`. A regra passou para `app/core/consultation_status.py`,
onde as duas direções saem da mesma tabela de apelidos.
"""

from __future__ import annotations

import uuid

import pytest
from fastapi.testclient import TestClient

pytest.importorskip("sqlmodel")

from sqlmodel import Session, create_engine, select

from app.core.config import settings
from app.core.consultation_status import (
    CANONICAL_CONSULTATION_STATUSES,
    normalize_consultation_status,
    raw_consultation_statuses,
)
from app.main import app
from app.models.consultation import ConsultationModel

pytestmark = pytest.mark.contract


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


# ── A tabela de apelidos ──


@pytest.mark.parametrize(
    ("cru", "canonico"),
    [
        ("active", "confirmed"),
        ("accepted", "confirmed"),
        ("in_progress", "confirmed"),
        ("requested", "pending"),
        ("new", "pending"),
        ("done", "completed"),
        ("closed", "completed"),
        ("canceled", "cancelled"),
        ("declined", "cancelled"),
    ],
)
def test_cada_apelido_normaliza_para_o_canonico(cru: str, canonico: str):
    assert normalize_consultation_status(cru) == canonico


@pytest.mark.parametrize("canonico", sorted(CANONICAL_CONSULTATION_STATUSES))
def test_canonico_normaliza_para_si_mesmo(canonico: str):
    assert normalize_consultation_status(canonico) == canonico


@pytest.mark.parametrize("entrada", [None, "", "   ", "bagunça", "CONFIRMADO"])
def test_valor_desconhecido_vira_pendente_e_nao_some(entrada):
    assert normalize_consultation_status(entrada) == "pending"


def test_maiuscula_e_espaco_nao_atrapalham():
    assert normalize_consultation_status("  DONE  ") == "completed"


def test_o_mapa_reverso_e_fechado():
    """Todo valor que `raw_consultation_statuses` devolve normaliza de volta."""
    for canonico in CANONICAL_CONSULTATION_STATUSES:
        crus = raw_consultation_statuses(canonico)
        assert canonico in crus
        for cru in crus:
            assert normalize_consultation_status(cru) == canonico


def test_o_mapa_reverso_cobre_o_que_as_listas_manuais_esqueciam():
    """As listas escritas à mão no código eram estas — e faltava o resto."""
    assert set(raw_consultation_statuses("confirmed")) > {"confirmed", "active"}
    assert {"accepted", "in_progress"} <= set(raw_consultation_statuses("confirmed"))
    assert {"canceled", "declined"} <= set(raw_consultation_statuses("cancelled"))
    assert {"requested", "new"} <= set(raw_consultation_statuses("pending"))
    assert {"done", "closed"} <= set(raw_consultation_statuses("completed"))


def test_varios_canonicos_de_uma_vez():
    juntos = set(raw_consultation_statuses("pending", "confirmed"))
    assert juntos == set(raw_consultation_statuses("pending")) | set(raw_consultation_statuses("confirmed"))


def test_nao_ha_mais_duas_copias_do_normalizador():
    """Contraprova: a regra vive num lugar só."""
    from app.routers import consultations as consultations_router
    from app.routers import management as management_router

    assert (
        consultations_router.normalize_consultation_status
        is management_router.normalize_consultation_status
        is normalize_consultation_status
    )


# ── O defeito, ponta a ponta ──


def _gravar_consulta_com_status_cru(consulta_id: str, status_cru: str) -> None:
    """Grava o apelido direto na coluna, como as linhas antigas estão."""
    engine = create_engine(settings.database_url_sync)
    with Session(engine) as db:
        consulta = db.exec(select(ConsultationModel).where(ConsultationModel.id == consulta_id)).one()
        consulta.status = status_cru
        db.add(consulta)
        db.commit()
    engine.dispose()


@pytest.fixture(scope="module")
def consulta(client: TestClient) -> dict:
    cliente_headers, cliente_id = _registrar(client, "ConsCliente")
    prof_headers, prof_id = _registrar(client, "ConsProf")

    perfil = client.post(
        "/api/v1/marketplace/professionals/me",
        headers=prof_headers,
        json={
            "display_name": "Consultor de Status",
            "headline": "Avaliação física",
            "bio": "Perfil usado para exercitar o filtro de status de consulta.",
            "specialties": ["forca"],
            "service_modes": ["online"],
            "city": "Sao Paulo",
            "state": "SP",
            "session_price_brl": 200.0,
            "is_active": True,
        },
    )
    assert perfil.status_code == 200, perfil.text

    criada = client.post(
        "/api/v1/consultations",
        headers=cliente_headers,
        json={"professional_id": _data(perfil)["id"], "topic": "Avaliação"},
    )
    assert criada.status_code in (200, 201), criada.text
    return {
        "id": _data(criada)["id"],
        "cliente": cliente_headers,
        "cliente_id": cliente_id,
        "prof_id": prof_id,
    }


@pytest.mark.parametrize(
    ("status_cru", "filtro"),
    [
        ("done", "completed"),
        ("closed", "completed"),
        ("canceled", "cancelled"),
        ("declined", "cancelled"),
        ("requested", "pending"),
        ("new", "pending"),
        ("accepted", "confirmed"),
        ("in_progress", "confirmed"),
    ],
)
def test_linha_gravada_com_apelido_aparece_no_filtro_canonico(
    client: TestClient, consulta, status_cru: str, filtro: str
):
    """Era o defeito: a listagem mostrava o canônico e o filtro não achava."""
    _gravar_consulta_com_status_cru(consulta["id"], status_cru)

    listagem = client.get("/api/v1/consultations", headers=consulta["cliente"])
    assert listagem.status_code == 200, listagem.text
    linhas = _data(listagem)
    exibida = next(item for item in linhas if item["id"] == consulta["id"])
    assert exibida["status"] == filtro, "a listagem já normalizava — este lado sempre funcionou"

    filtrada = client.get(f"/api/v1/consultations?status={filtro}", headers=consulta["cliente"])
    assert filtrada.status_code == 200, filtrada.text
    assert any(item["id"] == consulta["id"] for item in _data(filtrada)), (
        f"consulta gravada como {status_cru!r} sumiu do filtro {filtro!r}"
    )


def test_filtrar_pelo_proprio_apelido_tambem_funciona(client: TestClient, consulta):
    _gravar_consulta_com_status_cru(consulta["id"], "done")
    filtrada = client.get("/api/v1/consultations?status=done", headers=consulta["cliente"])
    assert filtrada.status_code == 200, filtrada.text
    assert any(item["id"] == consulta["id"] for item in _data(filtrada))
