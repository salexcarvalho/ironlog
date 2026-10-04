"""IronLog API — Verificação do id_token do Google.

`_verify_google_id_token` é o que separa "alguém apresentou um token" de "este
token é do nosso app, para este usuário, e ainda vale". Tinha 29% das linhas
nunca executadas: o único teste de login social que existia
(`test_social_login_creates_and_reuses_account`) faz `monkeypatch.setattr` na
própria função, então validava o handler e nunca a verificação.

O que estava aberto: a checagem de `aud` só roda quando há client id
configurado, e a ausência de configuração era tolerada sempre que
`settings.debug` fosse verdadeiro — que é o **default**. Um staging sem
`DEBUG=false` aceitava id_token emitido para qualquer app OAuth do Google.
Assinatura, `iss` e `email_verified` são legítimos num token desses: o atacante
registra o próprio app, faz a vítima entrar nele com o Google e apresenta aqui
o token resultante. Vira takeover por e-mail.

O gate passou a ser o ambiente (`_LOCAL_ENVS`), não a flag de debug.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import httpx
import pytest

pytest.importorskip("sqlmodel")

from fastapi import HTTPException

from app.core.config import settings
from app.routers import auth as auth_router

pytestmark = pytest.mark.contract

CLIENT_ID_LEGITIMO = "ironlog-app.apps.googleusercontent.com"
CLIENT_ID_DO_ATACANTE = "app-do-atacante.apps.googleusercontent.com"


def _exp(minutos: int = 30) -> str:
    return str(int((datetime.now(UTC) + timedelta(minutes=minutos)).timestamp()))


def _payload(**overrides) -> dict:
    base = {
        "sub": "109876543210987654321",
        "email": "vitima@example.com",
        "email_verified": "true",
        "iss": "https://accounts.google.com",
        "aud": CLIENT_ID_LEGITIMO,
        "exp": _exp(),
    }
    base.update(overrides)
    return base


class _RespostaFalsa:
    def __init__(self, status_code: int, corpo):
        self.status_code = status_code
        self._corpo = corpo

    def json(self):
        if isinstance(self._corpo, Exception):
            raise self._corpo
        return self._corpo


def _fake_tokeninfo(monkeypatch, *, status_code: int = 200, corpo=None, erro: Exception | None = None):
    """Substitui o httpx.AsyncClient usado só por esta função."""

    class _ClientFalso:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

        async def get(self, *args, **kwargs):
            if erro is not None:
                raise erro
            return _RespostaFalsa(status_code, corpo)

    monkeypatch.setattr(auth_router.httpx, "AsyncClient", _ClientFalso)


@pytest.fixture
def producao(monkeypatch):
    """Ambiente com client id configurado — o cenário que vai para o ar."""
    monkeypatch.setattr(settings, "app_env", "production")
    monkeypatch.setattr(settings, "debug", False)
    monkeypatch.setattr(settings, "google_oauth_client_ids", [CLIENT_ID_LEGITIMO])


async def _verificar(**kwargs) -> dict:
    return await auth_router._verify_google_id_token("id-token-qualquer")


# ── O buraco que motivou o arquivo ──


async def test_staging_sem_client_id_configurado_recusa(monkeypatch):
    """Antes aceitava: o gate era `debug`, cujo default é True."""
    monkeypatch.setattr(settings, "app_env", "staging")
    monkeypatch.setattr(settings, "debug", True)
    monkeypatch.setattr(settings, "google_oauth_client_ids", [])
    _fake_tokeninfo(monkeypatch, corpo=_payload(aud=CLIENT_ID_DO_ATACANTE))

    with pytest.raises(HTTPException) as exc:
        await _verificar()
    assert exc.value.status_code == 500
    assert "not configured" in exc.value.detail


@pytest.mark.parametrize("ambiente", ["homolog", "preview", "qa", "production"])
async def test_nenhum_ambiente_alem_do_local_roda_sem_client_id(monkeypatch, ambiente: str):
    monkeypatch.setattr(settings, "app_env", ambiente)
    monkeypatch.setattr(settings, "debug", True)
    monkeypatch.setattr(settings, "google_oauth_client_ids", [])
    _fake_tokeninfo(monkeypatch, corpo=_payload())

    with pytest.raises(HTTPException) as exc:
        await _verificar()
    assert exc.value.status_code == 500


@pytest.mark.parametrize("ambiente", ["development", "dev", "local", "test"])
async def test_desenvolvimento_local_continua_rodando_sem_configurar(monkeypatch, ambiente: str):
    """`make dev` não pode exigir um client id do Google."""
    monkeypatch.setattr(settings, "app_env", ambiente)
    monkeypatch.setattr(settings, "google_oauth_client_ids", [])
    _fake_tokeninfo(monkeypatch, corpo=_payload())

    payload = await _verificar()
    assert payload["sub"]


async def test_token_de_outro_app_oauth_e_recusado(producao, monkeypatch):
    """O ataque concreto: token assinado pelo Google, mas para o app do atacante."""
    _fake_tokeninfo(monkeypatch, corpo=_payload(aud=CLIENT_ID_DO_ATACANTE))

    with pytest.raises(HTTPException) as exc:
        await _verificar()
    assert exc.value.status_code == 401
    assert "audience" in exc.value.detail


# ── Demais checagens da função ──


async def test_token_valido_passa(producao, monkeypatch):
    _fake_tokeninfo(monkeypatch, corpo=_payload())
    payload = await _verificar()
    assert payload["email"] == "vitima@example.com"


async def test_id_token_vazio_da_400(producao):
    with pytest.raises(HTTPException) as exc:
        await auth_router._verify_google_id_token("")
    assert exc.value.status_code == 400


@pytest.mark.parametrize("issuer", ["accounts.google.com", "https://accounts.google.com"])
async def test_os_dois_issuers_oficiais_sao_aceitos(producao, monkeypatch, issuer: str):
    _fake_tokeninfo(monkeypatch, corpo=_payload(iss=issuer))
    assert await _verificar()


@pytest.mark.parametrize("issuer", ["https://accounts.google.com.evil.test", "", "https://login.microsoftonline.com"])
async def test_issuer_estranho_e_recusado(producao, monkeypatch, issuer: str):
    _fake_tokeninfo(monkeypatch, corpo=_payload(iss=issuer))
    with pytest.raises(HTTPException) as exc:
        await _verificar()
    assert exc.value.status_code == 401
    assert "issuer" in exc.value.detail


async def test_token_expirado_e_recusado(producao, monkeypatch):
    _fake_tokeninfo(monkeypatch, corpo=_payload(exp=_exp(-1)))
    with pytest.raises(HTTPException) as exc:
        await _verificar()
    assert exc.value.status_code == 401
    assert "Expired" in exc.value.detail


@pytest.mark.parametrize("exp", [None, "", "amanhã", "0"])
async def test_exp_ausente_ou_ilegivel_conta_como_expirado(producao, monkeypatch, exp):
    corpo = _payload()
    if exp is None:
        corpo.pop("exp")
    else:
        corpo["exp"] = exp
    _fake_tokeninfo(monkeypatch, corpo=corpo)

    with pytest.raises(HTTPException) as exc:
        await _verificar()
    assert exc.value.status_code == 401
    assert "Expired" in exc.value.detail


async def test_payload_sem_sub_e_recusado(producao, monkeypatch):
    corpo = _payload()
    corpo.pop("sub")
    _fake_tokeninfo(monkeypatch, corpo=corpo)

    with pytest.raises(HTTPException) as exc:
        await _verificar()
    assert exc.value.status_code == 401
    assert "payload" in exc.value.detail


async def test_tokeninfo_que_nao_devolve_200_vira_401(producao, monkeypatch):
    _fake_tokeninfo(monkeypatch, status_code=400, corpo={"error": "invalid_token"})
    with pytest.raises(HTTPException) as exc:
        await _verificar()
    assert exc.value.status_code == 401


async def test_google_fora_do_ar_vira_503_e_nao_500(producao, monkeypatch):
    """Indisponibilidade do provedor não é erro nosso — e não pode virar 500."""
    _fake_tokeninfo(monkeypatch, erro=httpx.ConnectTimeout("timeout"))
    with pytest.raises(HTTPException) as exc:
        await _verificar()
    assert exc.value.status_code == 503


async def test_varios_client_ids_configurados_aceitam_qualquer_um_deles(monkeypatch):
    """Android, iOS e web têm client ids diferentes no mesmo projeto Google."""
    outro = "ironlog-ios.apps.googleusercontent.com"
    monkeypatch.setattr(settings, "app_env", "production")
    monkeypatch.setattr(settings, "google_oauth_client_ids", [CLIENT_ID_LEGITIMO, outro])
    _fake_tokeninfo(monkeypatch, corpo=_payload(aud=outro))

    assert await _verificar()
