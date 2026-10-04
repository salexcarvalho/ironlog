"""IronLog API — Validação comum das rotas de upload.

Havia seis rotas de upload de imagem e cinco decisões diferentes sobre o mesmo
problema:

| Rota                                   | tipo | fallback por extensão | tamanho |
|----------------------------------------|------|-----------------------|---------|
| `branding` (8 endpoints)               | sim  | sim                   | sim     |
| `users` `/me/avatar`                   | sim  | sim                   | sim     |
| `management` `/whitelabel/logo`        | sim  | **não**               | sim     |
| `management` `/uploads/exercise-image` | sim  | **não**               | sim     |
| `social` `/workouts/{id}/share`        | **não** | —                  | **não** |
| `management` `.../{id}/illustration`   | sim  | **não**               | sim     |

As três sem fallback recusavam imagem legítima enviada como
`application/octet-stream` — o que navegador e cliente HTTP mandam com
frequência. A do social aceitava qualquer arquivo, de qualquer tamanho, e é
justamente a única que recebe conteúdo de usuário final para um feed público.

A regra passou para `app/core/uploads.py`. Estes testes são o contrato dela.
"""

from __future__ import annotations

import io
import uuid

import pytest
from fastapi.testclient import TestClient

pytest.importorskip("sqlmodel")
pytest.importorskip("PIL")

from PIL import Image

from app.core.uploads import IMAGE_TYPES, MAX_IMAGE_BYTES
from app.main import app

pytestmark = pytest.mark.contract


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def _data(response):
    body = response.json()
    return body["data"] if isinstance(body, dict) and "data" in body else body


def _error(response) -> dict:
    body = response.json()
    assert "error" in body, f"resposta sem envelope de erro: {body}"
    return body["error"]


def _png(size: tuple[int, int] = (128, 128)) -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", size, "#0C6C76").save(buffer, "PNG")
    return buffer.getvalue()


def _grande() -> bytes:
    return b"\x89PNG\r\n\x1a\n" + b"\x00" * (MAX_IMAGE_BYTES + 1024)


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
def academia(client: TestClient) -> dict:
    headers, _ = _registrar(client, "UpAcademia")
    resposta = client.post(
        "/api/v1/management/gyms",
        headers=headers,
        params={"name": "Academia Upload", "slug": f"upload-{uuid.uuid4().hex[:8]}"},
    )
    assert resposta.status_code == 200, resposta.text
    gym_id = _data(resposta)["id"]
    return {"headers": {**headers, "X-Gym-Id": gym_id}, "gym_id": gym_id}


# ── Logo da academia ──


def test_logo_aceita_png(client: TestClient, academia):
    resposta = client.post(
        "/api/v1/management/whitelabel/logo",
        headers=academia["headers"],
        files={"logo": ("logo.png", _png(), "image/png")},
    )
    assert resposta.status_code == 200, resposta.text


def test_logo_aceita_png_com_content_type_generico(client: TestClient, academia):
    """Era recusado: esta rota não tinha o fallback que `branding` já usava."""
    resposta = client.post(
        "/api/v1/management/whitelabel/logo",
        headers=academia["headers"],
        files={"logo": ("logo.png", _png(), "application/octet-stream")},
    )
    assert resposta.status_code == 200, resposta.text


def test_logo_recusa_tipo_invalido(client: TestClient, academia):
    resposta = client.post(
        "/api/v1/management/whitelabel/logo",
        headers=academia["headers"],
        files={"logo": ("script.sh", b"#!/bin/sh\n", "application/octet-stream")},
    )
    assert resposta.status_code == 400, resposta.text


def test_logo_recusa_arquivo_grande(client: TestClient, academia):
    resposta = client.post(
        "/api/v1/management/whitelabel/logo",
        headers=academia["headers"],
        files={"logo": ("gigante.png", _grande(), "image/png")},
    )
    assert resposta.status_code == 413, resposta.text


# ── Imagem de exercício ──


def test_imagem_de_exercicio_aceita_svg(client: TestClient, academia):
    """SVG entra aqui porque o autor é a academia, sob `exercises:write`.

    É conteúdo curado, não upload de usuário final — daí a exceção à regra
    padrão, que deixa SVG de fora por ser executável no navegador.
    """
    resposta = client.post(
        "/api/v1/management/uploads/exercise-image",
        headers=academia["headers"],
        files={"image": ("agachamento.svg", b"<svg xmlns='http://www.w3.org/2000/svg'/>", "image/svg+xml")},
    )
    assert resposta.status_code == 200, resposta.text


def test_imagem_de_exercicio_aceita_content_type_generico(client: TestClient, academia):
    resposta = client.post(
        "/api/v1/management/uploads/exercise-image",
        headers=academia["headers"],
        files={"image": ("agachamento.png", _png(), "application/octet-stream")},
    )
    assert resposta.status_code == 200, resposta.text


def test_imagem_de_exercicio_recusa_arquivo_grande(client: TestClient, academia):
    resposta = client.post(
        "/api/v1/management/uploads/exercise-image",
        headers=academia["headers"],
        files={"image": ("gigante.png", _grande(), "image/png")},
    )
    assert resposta.status_code == 413, resposta.text


# ── Compartilhamento social ──


def _criar_treino(client: TestClient, headers: dict) -> str:
    from datetime import UTC, datetime

    agora = datetime.now(UTC).isoformat()
    session_id = f"ws_{uuid.uuid4().hex[:12]}"
    resposta = client.post(
        "/api/v1/sync/push",
        headers=headers,
        json={
            "operations": [
                {
                    "type": "create",
                    "entity": "workout_session",
                    "id": session_id,
                    "local_timestamp": agora,
                    "data": {"id": session_id, "name": "Treino", "started_at": agora, "exercises": []},
                }
            ],
            "last_sync_at": None,
        },
    )
    assert resposta.status_code == 200, resposta.text
    return _data(resposta)["synced"][0]["server_id"]


def test_compartilhar_sem_imagem_continua_funcionando(client: TestClient):
    headers, _ = _registrar(client, "UpShareSemImg")
    workout_id = _criar_treino(client, headers)

    resposta = client.post(
        f"/api/v1/social/workouts/{workout_id}/share",
        headers=headers,
        data={"caption": "Treino de hoje"},
    )
    assert resposta.status_code in (200, 201), resposta.text


def test_compartilhar_com_png_funciona(client: TestClient):
    headers, _ = _registrar(client, "UpShareImg")
    workout_id = _criar_treino(client, headers)

    resposta = client.post(
        f"/api/v1/social/workouts/{workout_id}/share",
        headers=headers,
        files={"image": ("treino.png", _png(), "image/png")},
        data={"caption": "Com foto"},
    )
    assert resposta.status_code in (200, 201), resposta.text


def test_compartilhar_recusa_arquivo_que_nao_e_imagem(client: TestClient):
    """A rota não validava nada — aceitava qualquer arquivo no feed público."""
    headers, _ = _registrar(client, "UpShareRuim")
    workout_id = _criar_treino(client, headers)

    resposta = client.post(
        f"/api/v1/social/workouts/{workout_id}/share",
        headers=headers,
        files={"image": ("payload.sh", b"#!/bin/sh\nrm -rf /\n", "application/x-sh")},
    )

    assert resposta.status_code == 400, resposta.text
    assert _error(resposta)["code"] == "INVALID_REQUEST"


def test_compartilhar_recusa_arquivo_grande(client: TestClient):
    """Sem limite, o feed público era caminho aberto para encher o storage."""
    headers, _ = _registrar(client, "UpShareGrande")
    workout_id = _criar_treino(client, headers)

    resposta = client.post(
        f"/api/v1/social/workouts/{workout_id}/share",
        headers=headers,
        files={"image": ("gigante.png", _grande(), "image/png")},
    )

    assert resposta.status_code == 413, resposta.text


def test_compartilhar_nao_aceita_svg(client: TestClient):
    """SVG é executável no navegador; num feed público isso é XSS armazenado."""
    headers, _ = _registrar(client, "UpShareSvg")
    workout_id = _criar_treino(client, headers)

    resposta = client.post(
        f"/api/v1/social/workouts/{workout_id}/share",
        headers=headers,
        files={"image": ("x.svg", b"<svg onload='alert(1)'/>", "image/svg+xml")},
    )

    assert resposta.status_code == 400, resposta.text


# ── Contrato do validador ──


def test_o_conjunto_padrao_nao_inclui_svg():
    assert "image/svg+xml" not in IMAGE_TYPES
    assert {"image/jpeg", "image/png", "image/webp"} == IMAGE_TYPES


def test_o_limite_padrao_e_de_cinco_megabytes():
    assert MAX_IMAGE_BYTES == 5 * 1024 * 1024


# ── Ilustração de ficha ──
#
# Sexta rota de upload. Não estava na tabela acima porque a varredura anterior
# não a encontrou: 63% das linhas dela nunca eram executadas por teste nenhum.
# Repetia exatamente o defeito do logo — tipo checado sem fallback por extensão,
# e o `content_type` cru do cliente indo para o storage.


@pytest.fixture(scope="module")
def ficha(client: TestClient, academia) -> str:
    exercicios = _data(client.get("/api/v1/management/exercises", headers=academia["headers"]))["items"]
    criada = client.post(
        "/api/v1/management/workout-templates",
        headers=academia["headers"],
        json={
            "name": f"Ficha ilustrada {uuid.uuid4().hex[:6]}",
            "exercises": [{"exercise_id": exercicios[0]["id"], "order_index": 0}],
        },
    )
    assert criada.status_code in (200, 201), criada.text
    return _data(criada)["id"]


def test_ilustracao_aceita_png(client: TestClient, academia, ficha):
    resposta = client.post(
        f"/api/v1/management/workout-templates/{ficha}/illustration",
        headers=academia["headers"],
        files={"image": ("ficha.png", _png((64, 64)), "image/png")},
    )
    assert resposta.status_code == 200, resposta.text
    assert _data(resposta)["image_url"]


def test_ilustracao_aceita_png_com_content_type_generico(client: TestClient, academia, ficha):
    """Era recusado: esta rota não tinha o fallback por extensão."""
    resposta = client.post(
        f"/api/v1/management/workout-templates/{ficha}/illustration",
        headers=academia["headers"],
        files={"image": ("ficha.png", _png((64, 64)), "application/octet-stream")},
    )
    assert resposta.status_code == 200, resposta.text


def test_ilustracao_aceita_svg(client: TestClient, academia, ficha):
    """Mesma exceção do exercise-image: o autor é a academia, sob `templates:write`."""
    resposta = client.post(
        f"/api/v1/management/workout-templates/{ficha}/illustration",
        headers=academia["headers"],
        files={"image": ("ficha.svg", b"<svg xmlns='http://www.w3.org/2000/svg'/>", "image/svg+xml")},
    )
    assert resposta.status_code == 200, resposta.text


def test_ilustracao_recusa_tipo_invalido(client: TestClient, academia, ficha):
    resposta = client.post(
        f"/api/v1/management/workout-templates/{ficha}/illustration",
        headers=academia["headers"],
        files={"image": ("planilha.xlsx", b"PK\x03\x04qualquer coisa", "application/octet-stream")},
    )
    assert resposta.status_code == 400, resposta.text


def test_ilustracao_recusa_arquivo_grande(client: TestClient, academia, ficha):
    resposta = client.post(
        f"/api/v1/management/workout-templates/{ficha}/illustration",
        headers=academia["headers"],
        files={"image": ("gigante.png", _grande(), "image/png")},
    )
    assert resposta.status_code == 413, resposta.text


def test_ilustracao_de_ficha_de_outra_academia_da_404(client: TestClient, academia, ficha):
    outra_headers, _ = _registrar(client, "UpOutra")
    outra = client.post(
        "/api/v1/management/gyms",
        headers=outra_headers,
        params={"name": "Outra Upload", "slug": f"upload-outra-{uuid.uuid4().hex[:8]}"},
    )
    assert outra.status_code == 200, outra.text
    headers = {**outra_headers, "X-Gym-Id": _data(outra)["id"]}

    resposta = client.post(
        f"/api/v1/management/workout-templates/{ficha}/illustration",
        headers=headers,
        files={"image": ("ficha.png", _png((64, 64)), "image/png")},
    )
    assert resposta.status_code == 404, resposta.text
