"""IronLog API — Métricas públicas ecoavam identificador de volta.

`GET /health/metrics` não tinha autenticação, e o middleware de observabilidade
gravava `request.url.path` **cru**. Reproduzido antes da correção: três chamadas
a `/api/v1/whitelabel/config/academia-secreta-1dcde7f4` e o slug aparecia em
`top_paths` para qualquer um que pedisse as métricas.

Vale para todo caminho com parâmetro — id de usuário, de consulta, de perfil
profissional, de template. O endpoint ainda devolvia volume de tráfego,
latência e contagem de 401/403/CSRF/5xx: reconhecimento pronto para quem
estivesse sondando a API.

Além do vazamento, era um defeito na própria métrica: cada id virava um balde
próprio, então `top_paths` listava identificadores, não rotas — inútil para o
que a métrica existe.

Duas correções: o rótulo passou a ser o template da rota
(`/api/v1/whitelabel/config/{gym_slug}`), e o endpoint exige superusuário.
"""

from __future__ import annotations

import re
import uuid

import pytest
from fastapi.testclient import TestClient

pytest.importorskip("sqlmodel")

from sqlmodel import Session, create_engine, select

from app.core.config import settings
from app.main import _rotulo_de_rota, app
from app.models.user import UserModel

pytestmark = [pytest.mark.lgpd, pytest.mark.contract]

ROTA = "/api/v1/health/metrics"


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


@pytest.fixture(scope="module")
def superusuario(client: TestClient) -> dict[str, str]:
    headers, user_id = _registrar(client, "ObsSuper")
    engine = create_engine(settings.database_url_sync)
    with Session(engine) as db:
        usuario = db.exec(select(UserModel).where(UserModel.id == user_id)).one()
        usuario.is_superuser = True
        db.add(usuario)
        db.commit()
    engine.dispose()
    return headers


# ── O endpoint ──


def test_metricas_anonimas_sao_recusadas(client: TestClient):
    assert client.get(ROTA).status_code in (401, 403)


def test_usuario_comum_nao_le_metricas(client: TestClient):
    comum, _ = _registrar(client, "ObsComum")
    assert client.get(ROTA, headers=comum).status_code == 403


def test_superusuario_le_metricas(client: TestClient, superusuario):
    resposta = client.get(ROTA, headers=superusuario)
    assert resposta.status_code == 200, resposta.text
    assert "requests_total" in _data(resposta)["metrics"]


def test_health_simples_continua_publico(client: TestClient):
    """Liveness é scrapeado pelo healthcheck do container — não pode exigir token."""
    assert client.get("/api/v1/health").status_code == 200


# ── O rótulo ──


def test_identificador_na_url_nao_vira_rotulo(client: TestClient, superusuario):
    """Era o vazamento: o slug ia cru para `top_paths`."""
    slug = f"academia-secreta-{uuid.uuid4().hex[:8]}"
    for _ in range(3):
        client.get(f"/api/v1/whitelabel/config/{slug}")

    caminhos = [t["path"] for t in _data(client.get(ROTA, headers=superusuario))["metrics"]["top_paths"]]
    assert not any(slug in caminho for caminho in caminhos), f"slug vazou em top_paths: {caminhos}"


#: Prefixos de id usados pelo projeto, mais qualquer token hexadecimal longo.
_MARCAS_DE_ID = re.compile(r"(usr_|gym_|ex_|con_|cmg_|perm_|ws_|mg_|tpl_|gm_|op_|[0-9a-f]{8,})")


def test_nenhum_rotulo_carrega_identificador(client: TestClient, superusuario):
    """Asserção sobre a propriedade, não sobre um caminho específico do top 10.

    Todo balde tem de ser template de rota (`{param}`) ou o rótulo fixo. Um id
    cru em qualquer posição cai aqui, independente de quais rotas dominam o top
    10 nesta execução.
    """
    for _ in range(3):
        client.get(f"/api/v1/whitelabel/config/qualquer-{uuid.uuid4().hex[:6]}")

    caminhos = [t["path"] for t in _data(client.get(ROTA, headers=superusuario))["metrics"]["top_paths"]]
    assert caminhos
    for caminho in caminhos:
        if caminho == "<sem rota>":
            continue
        for segmento in caminho.strip("/").split("/"):
            if segmento.startswith("{") and segmento.endswith("}"):
                continue
            assert not _MARCAS_DE_ID.search(segmento), f"identificador no rótulo da métrica: {caminho}"


def test_o_helper_devolve_o_template_e_nao_o_valor(client: TestClient):
    """Unidade: é o template que vai para a métrica, com o parâmetro no formato."""

    class _RotaFalsa:
        path = "/api/v1/whitelabel/config/{gym_slug}"

    class _RequisicaoFalsa:
        scope = {"route": _RotaFalsa()}

    assert _rotulo_de_rota(_RequisicaoFalsa()) == "/api/v1/whitelabel/config/{gym_slug}"


def test_url_sem_rota_nenhuma_vira_rotulo_fixo(client: TestClient, superusuario):
    """Varredura de scanner não pode poluir o contador nem ecoar a URL."""
    marcador = f"varredura-{uuid.uuid4().hex[:8]}"
    for _ in range(3):
        client.get(f"/api/v1/{marcador}/../../etc/passwd")

    caminhos = [t["path"] for t in _data(client.get(ROTA, headers=superusuario))["metrics"]["top_paths"]]
    assert not any(marcador in caminho for caminho in caminhos), caminhos


def test_rotulo_de_requisicao_sem_rota(client: TestClient):
    """Unidade do helper, sem depender de o balde entrar no top 10."""

    class _RequisicaoFalsa:
        scope: dict = {}

    assert _rotulo_de_rota(_RequisicaoFalsa()) == "<sem rota>"
