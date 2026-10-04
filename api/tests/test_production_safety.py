"""IronLog API — Guarda de configuração para ambiente de produção.

`Settings.validate_production_safety` é o único ponto que impede a API de subir
em produção com default de desenvolvimento. Tinha 67% das linhas nunca
executadas por teste nenhum — e a checagem mais importante simplesmente não
existia: `SECRET_KEY`, que assina e verifica **todo** JWT da API, ficava no
default `dev-secret-key-change-in-production`, que está no repositório.

O efeito de subir assim não é "config fraca": é falsificar token de qualquer
papel em qualquer academia, porque `verify_token` aceita o que a mesma chave
pública assinou.

Estes testes são o contrato do guard, checagem por checagem.
"""

from __future__ import annotations

import pytest

pytest.importorskip("pydantic_settings")

from app.core.config import Settings

pytestmark = pytest.mark.contract

CHAVE_FORTE = "x" * 48

BASE_PRODUCAO: dict[str, object] = {
    "app_env": "production",
    "debug": False,
    "secret_key": CHAVE_FORTE,
    "minio_secret_key": "storage-secret-de-verdade",
    "auth_cookie_enabled": True,
    "auth_cookie_secure": True,
    "cors_origins": ["https://app.ironlog.com.br"],
    "seed_dashboard_enabled": False,
}


def _producao(**overrides) -> Settings:
    return Settings(**{**BASE_PRODUCAO, **overrides})


def _recusa(mensagem: str, **overrides) -> None:
    with pytest.raises(ValueError, match=mensagem):
        _producao(**overrides)


def test_producao_valida_sobe():
    settings = _producao()
    assert settings.app_env == "production"
    assert settings.secret_key == CHAVE_FORTE


# ── SECRET_KEY ──


def test_producao_recusa_a_chave_default_do_repositorio():
    _recusa("SECRET_KEY", secret_key="dev-secret-key-change-in-production")


def test_producao_recusa_chave_vazia():
    _recusa("SECRET_KEY", secret_key="")


@pytest.mark.parametrize("fraca", ["change-me", "changeme", "secret"])
def test_producao_recusa_chaves_notoriamente_fracas(fraca: str):
    _recusa("SECRET_KEY", secret_key=fraca)


def test_producao_recusa_chave_curta_mesmo_que_inedita():
    """31 caracteres aleatórios ainda é pouco para HS256."""
    _recusa("SECRET_KEY", secret_key="a1b2c3d4e5f6g7h8i9j0k1l2m3n4o5p")


def test_desenvolvimento_continua_aceitando_o_default():
    """O guard não pode quebrar quem só roda `make dev`."""
    settings = Settings(app_env="development", secret_key="dev-secret-key-change-in-production")
    assert settings.secret_key == "dev-secret-key-change-in-production"


# ── Demais defaults perigosos ──


def test_producao_recusa_debug_ligado():
    _recusa("DEBUG", debug=True)


@pytest.mark.parametrize("chave", ["minioadmin", "minioadmin123"])
def test_producao_recusa_credencial_default_do_storage(chave: str):
    _recusa("MINIO_SECRET_KEY", minio_secret_key=chave)


def test_producao_recusa_cookie_sem_secure():
    _recusa("AUTH_COOKIE_SECURE", auth_cookie_secure=False)


def test_producao_recusa_localhost_no_cors():
    _recusa("CORS_ORIGINS", cors_origins=["https://app.ironlog.com.br", "http://localhost:3000"])


def test_producao_recusa_cors_curinga():
    """`allow_credentials=True` em app/main.py — `*` ali é CORS aberto."""
    _recusa("CORS_ORIGINS", cors_origins=["*"])


def test_producao_recusa_senha_default_do_seed():
    _recusa(
        "SEED_DASHBOARD_ADMIN_PASSWORD",
        seed_dashboard_enabled=True,
        seed_dashboard_admin_password="ChangeMe123!",
        seed_dashboard_admin_email="admin@ironlog.com.br",
    )


def test_producao_recusa_email_local_do_seed():
    _recusa(
        "SEED_DASHBOARD_ADMIN_EMAIL",
        seed_dashboard_enabled=True,
        seed_dashboard_admin_password="uma-senha-forte-de-verdade",
        seed_dashboard_admin_email="admin@ironlog.local",
    )


def test_samesite_none_exige_secure_em_qualquer_ambiente():
    """Esta regra não é condicionada a produção — e não deve passar a ser."""
    with pytest.raises(ValueError, match="AUTH_COOKIE_SECURE"):
        Settings(app_env="development", auth_cookie_samesite="none", auth_cookie_secure=False)


@pytest.mark.parametrize("alias", ["prod", "PRODUCTION", " Production "])
def test_o_guard_reconhece_os_apelidos_de_producao(alias: str):
    _recusa("SECRET_KEY", app_env=alias, secret_key="dev-secret-key-change-in-production")
