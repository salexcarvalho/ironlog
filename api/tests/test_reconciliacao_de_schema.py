"""IronLog API — o boot precisa alcançar coluna nova em tabela velha.

`create_all` cria tabela que falta e ignora tabela que já existe, inclusive
quando o modelo ganhou coluna. Quem cobria essa lacuna eram funções escritas à
mão, uma por tabela, então cada coluna nova dependia de alguém lembrar de
atualizá-las.

Ninguém lembrou quando `muscle_groups.gym_id` entrou. Em banco criado antes
disso, `GET /management/muscle-groups` respondia **500 — `no such column`**. A
suíte não pegava porque teste cria banco do zero, e banco do zero nunca tem
tabela velha; quem mostrou foi o E2E do dashboard contra a API real.

Os testes abaixo montam justamente o que a suíte normal não tem: uma tabela
antiga, sem a coluna.
"""

from __future__ import annotations

import pytest

pytest.importorskip("sqlmodel")

import sqlalchemy as sa

from app.core.database import _reconciliar_colunas_faltantes

pytestmark = pytest.mark.migration


def _colunas(engine: sa.Engine, tabela: str) -> set[str]:
    return {c["name"] for c in sa.inspect(engine).get_columns(tabela)}


@pytest.fixture
def engine(tmp_path) -> sa.Engine:
    motor = sa.create_engine(f"sqlite:///{tmp_path / 'velho.db'}")
    yield motor
    motor.dispose()


def test_coluna_nova_entra_em_tabela_que_ja_existia(engine: sa.Engine):
    """O caso real: `muscle_groups` sem `gym_id` derrubava a rota de gestão."""
    with engine.begin() as conn:
        conn.execute(sa.text("CREATE TABLE muscle_groups (id VARCHAR PRIMARY KEY, name VARCHAR, color_hex VARCHAR)"))
        conn.execute(sa.text("INSERT INTO muscle_groups (id, name, color_hex) VALUES ('mg_x', 'Peito', '#FF0000')"))

    assert "gym_id" not in _colunas(engine, "muscle_groups")

    with engine.begin() as conn:
        _reconciliar_colunas_faltantes(conn)

    assert "gym_id" in _colunas(engine, "muscle_groups")


def test_a_linha_que_ja_existia_continua_la(engine: sa.Engine):
    """Adicionar coluna não pode custar dado: `gym_id` nulo é o catálogo global."""
    with engine.begin() as conn:
        conn.execute(sa.text("CREATE TABLE muscle_groups (id VARCHAR PRIMARY KEY, name VARCHAR, color_hex VARCHAR)"))
        conn.execute(sa.text("INSERT INTO muscle_groups (id, name, color_hex) VALUES ('mg_x', 'Peito', '#FF0000')"))
    with engine.begin() as conn:
        _reconciliar_colunas_faltantes(conn)

    with engine.connect() as conn:
        linha = conn.execute(sa.text("SELECT id, name, gym_id FROM muscle_groups")).one()
    assert linha[0] == "mg_x"
    assert linha[1] == "Peito"
    assert linha[2] is None


def test_tabela_que_nao_existe_e_ignorada(engine: sa.Engine):
    """Criar tabela é trabalho do `create_all`, que roda antes."""
    with engine.begin() as conn:
        conn.execute(sa.text("CREATE TABLE muscle_groups (id VARCHAR PRIMARY KEY, name VARCHAR, color_hex VARCHAR)"))
    with engine.begin() as conn:
        _reconciliar_colunas_faltantes(conn)

    assert set(sa.inspect(engine).get_table_names()) == {"muscle_groups"}


def test_obrigatoria_sem_default_nao_e_inventada(engine: sa.Engine, caplog):
    """Preencher linha existente é decisão de migration, não de boot."""
    with engine.begin() as conn:
        conn.execute(sa.text("CREATE TABLE users (id VARCHAR PRIMARY KEY)"))
        conn.execute(sa.text("INSERT INTO users (id) VALUES ('usr_x')"))

    with engine.begin() as conn:
        _reconciliar_colunas_faltantes(conn)

    colunas = _colunas(engine, "users")
    # `email` é NOT NULL sem default no servidor: não dá para inventar valor
    # para a linha que já está lá.
    assert "email" not in colunas
    # `avatar_url` é nula — essa entra.
    assert "avatar_url" in colunas


def test_rodar_de_novo_nao_muda_nada(engine: sa.Engine):
    """Idempotência: o boot roda isto toda vez que a aplicação sobe."""
    with engine.begin() as conn:
        conn.execute(sa.text("CREATE TABLE muscle_groups (id VARCHAR PRIMARY KEY, name VARCHAR, color_hex VARCHAR)"))
    with engine.begin() as conn:
        _reconciliar_colunas_faltantes(conn)
    primeira = _colunas(engine, "muscle_groups")

    with engine.begin() as conn:
        _reconciliar_colunas_faltantes(conn)

    assert _colunas(engine, "muscle_groups") == primeira
