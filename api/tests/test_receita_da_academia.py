"""IronLog API — Receita em `GET /management/metrics/global`.

`estimated_revenue` era `0.0` escrito à mão, com um comentário dizendo que
faltava acompanhar assinatura. O dashboard exibia esse zero como se fosse a
receita da academia — número inventado ocupando o lugar de um real.

Com `InvoiceModel` existindo, o dado passou a existir. O que estes testes
travam:

- só entra fatura **paga**: `pending` é cobrança emitida, não dinheiro
  recebido, e contá-la infla a receita com o que talvez nunca seja pago;
- só entra quem é membro **desta** academia — receita de uma não pode aparecer
  na outra;
- o valor sai em reais, e as faturas são guardadas em centavos.

Marcadores `tenant` e `contract`.
"""

from __future__ import annotations

import uuid
from datetime import datetime

import pytest
from fastapi.testclient import TestClient

pytest.importorskip("sqlmodel")

from sqlmodel import Session, create_engine

from app.core.config import settings
from app.core.datetime_utils import utc_now_naive
from app.main import app
from app.models.payment import InvoiceModel

pytestmark = [pytest.mark.tenant, pytest.mark.contract]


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
        params={"name": "Academia Receita", "slug": f"receita-{uuid.uuid4().hex[:8]}"},
    )
    assert resposta.status_code == 200, resposta.text
    return _data(resposta)["id"]


def _gravar_fatura(user_id: str, centavos: int, status: str, pago_em: datetime | None = None) -> None:
    engine = create_engine(settings.database_url_sync)
    with Session(engine) as db:
        db.add(
            InvoiceModel(
                id=f"inv_{uuid.uuid4().hex[:12]}",
                user_id=user_id,
                provider="asaas",
                provider_payment_id=f"pay_{uuid.uuid4().hex[:10]}",
                method="pix",
                amount_cents=centavos,
                currency="BRL",
                status=status,
                description="Mensalidade",
                paid_at=pago_em,
            )
        )
        db.commit()


def _receita(client: TestClient, headers: dict[str, str], gym_id: str) -> float:
    resposta = client.get(
        "/api/v1/management/metrics/global",
        headers={**headers, "X-Gym-Id": gym_id},
    )
    assert resposta.status_code == 200, resposta.text
    return _data(resposta)["estimated_revenue"]


def test_soma_apenas_as_faturas_pagas(client: TestClient):
    headers, user_id = _registrar(client, "ReceitaPaga")
    gym_id = _criar_academia(client, headers)

    assert _receita(client, headers, gym_id) == 0.0, "sem fatura paga a receita é zero de verdade"

    _gravar_fatura(user_id, 14990, "paid", utc_now_naive())
    _gravar_fatura(user_id, 9900, "pending")
    _gravar_fatura(user_id, 5000, "failed")

    assert _receita(client, headers, gym_id) == 149.90, "pendente e falha não são dinheiro recebido"


def test_receita_de_outra_academia_nao_aparece(client: TestClient):
    """O isolamento por academia vale para dinheiro como vale para o resto."""
    headers_a, user_a = _registrar(client, "ReceitaAcadA")
    gym_a = _criar_academia(client, headers_a)

    headers_b, user_b = _registrar(client, "ReceitaAcadB")
    gym_b = _criar_academia(client, headers_b)

    _gravar_fatura(user_a, 20000, "paid", utc_now_naive())
    _gravar_fatura(user_b, 30000, "paid", utc_now_naive())

    assert _receita(client, headers_a, gym_a) == 200.0
    assert _receita(client, headers_b, gym_b) == 300.0


def test_valor_sai_em_reais_e_nao_em_centavos(client: TestClient):
    headers, user_id = _registrar(client, "ReceitaUnidade")
    gym_id = _criar_academia(client, headers)

    _gravar_fatura(user_id, 12345, "paid", utc_now_naive())

    assert _receita(client, headers, gym_id) == 123.45
