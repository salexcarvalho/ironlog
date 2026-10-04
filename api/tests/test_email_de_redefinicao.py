"""IronLog API — Envio do e-mail de redefinição de senha (`API_PLAN.md` §2).

`POST /auth/forgot-password` gerava o token, gravava e chamava
`_send_reset_email`, cujo corpo inteiro era um `logger.info` com um
`# TODO: integrate email provider` em cima. Em produção nada saía, e a resposta
ao usuário — "If the email exists, a reset link has been sent" — afirmava o
contrário. Quem esquecia a senha não voltava para a conta.

O que estes testes travam:

- com SMTP configurado, o e-mail **sai**, e leva o token no link;
- sem SMTP, nada é enviado e o log registra WARNING — o `info` de antes se
  perdia entre milhares de linhas e ninguém sabia que a recuperação estava
  inoperante;
- a resposta HTTP é a mesma nos dois casos, e a mesma para e-mail que não
  existe: dizer "não enviamos" revelaria quais e-mails estão cadastrados;
- falha do servidor de e-mail não vira erro 500 para quem pediu.

Marcador `contract`.
"""

from __future__ import annotations

import smtplib
import uuid
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import app
from app.services import email as servico

pytestmark = pytest.mark.contract

MENSAGEM_GENERICA = "If the email exists, a reset link has been sent"


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def _data(resposta):
    corpo = resposta.json()
    return corpo["data"] if isinstance(corpo, dict) and "data" in corpo else corpo


def _registrar(client: TestClient, nome: str) -> str:
    email = f"{nome.lower()}-{uuid.uuid4().hex[:8]}@example.com"
    resposta = client.post(
        "/api/v1/auth/register",
        json={"name": nome, "email": email, "password": "securePassword123!"},
    )
    assert resposta.status_code in (200, 201), resposta.text
    return email


@pytest.fixture
def smtp_configurado(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(settings, "smtp_host", "smtp.exemplo.test")
    monkeypatch.setattr(settings, "smtp_user", "usuario")
    monkeypatch.setattr(settings, "smtp_password", "senha")


def _pedir_redefinicao(client: TestClient, email: str):
    return client.post("/api/v1/auth/forgot-password", json={"email": email})


def test_com_smtp_configurado_o_email_sai_com_o_link(client: TestClient, smtp_configurado):
    email = _registrar(client, "EmailSai")

    with patch("app.services.email.smtplib.SMTP") as fake:
        servidor = MagicMock()
        fake.return_value.__enter__.return_value = servidor
        resposta = _pedir_redefinicao(client, email)

    assert resposta.status_code == 200, resposta.text
    assert servidor.send_message.called, "o e-mail de redefinição não foi enviado"

    mensagem = servidor.send_message.call_args[0][0]
    assert mensagem["To"] == email
    corpo = mensagem.get_body(preferencelist=("plain",)).get_content()
    assert settings.password_reset_url_base in corpo
    assert "token=" in corpo, "o link precisa carregar o token, senão não redefine nada"


def test_sem_smtp_nada_e_enviado_e_o_aviso_e_warning(client: TestClient, monkeypatch, caplog):
    """O log de antes era `info` e passava despercebido."""
    monkeypatch.setattr(settings, "smtp_host", None)
    email = _registrar(client, "EmailSemSmtp")

    with patch("app.services.email.smtplib.SMTP") as fake, caplog.at_level("WARNING"):
        resposta = _pedir_redefinicao(client, email)

    assert resposta.status_code == 200
    assert not fake.called, "sem servidor configurado não há para onde enviar"
    assert any("NAO enviado" in r.message or "NAO enviado" in r.getMessage() for r in caplog.records)


def test_falha_do_servidor_de_email_nao_vira_erro_para_quem_pediu(client: TestClient, smtp_configurado):
    email = _registrar(client, "EmailFalha")

    with patch("app.services.email.smtplib.SMTP", side_effect=smtplib.SMTPException("recusado")):
        resposta = _pedir_redefinicao(client, email)

    assert resposta.status_code == 200
    assert _data(resposta)["message"] == MENSAGEM_GENERICA


def test_email_inexistente_responde_igual(client: TestClient, smtp_configurado):
    """A resposta não pode revelar quais e-mails estão cadastrados."""
    with patch("app.services.email.smtplib.SMTP") as fake:
        servidor = MagicMock()
        fake.return_value.__enter__.return_value = servidor
        resposta = _pedir_redefinicao(client, f"ninguem-{uuid.uuid4().hex[:8]}@example.com")

    assert resposta.status_code == 200
    assert _data(resposta)["message"] == MENSAGEM_GENERICA
    assert not servidor.send_message.called, "não existe destinatário para quem enviar"


def test_o_link_leva_o_token_ao_reset(client: TestClient):
    """O token do link é o que `POST /auth/reset-password` consome."""
    link = servico.link_de_redefinicao("tok_123")
    assert link.endswith("token=tok_123")
    assert link.startswith(settings.password_reset_url_base)


def test_configurado_reflete_a_presenca_do_host(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(settings, "smtp_host", None)
    assert servico.configurado() is False
    monkeypatch.setattr(settings, "smtp_host", "smtp.exemplo.test")
    assert servico.configurado() is True
