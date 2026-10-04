"""IronLog API — o histórico de migrations tem que construir o banco sozinho.

Esta auditoria descobriu que `alembic upgrade head` **não funcionava em banco
vazio**: a primeira revisão era a 001, que cria `gym_memberships` com FK para
`users`, e nenhuma migration criava `users`. Dezenove das 37 tabelas — `users`,
`exercises`, `workout_sessions`, `consultations`, `gym_brandings` — só existiam
porque `init_db()`/`ensure_runtime_schema()` chamam `SQLModel.metadata.create_all`
no boot. Migration carregava só delta sobre um schema que ninguém versionava.

A causa de fundo era silenciosa: `alembic/env.py` define
`target_metadata = SQLModel.metadata` mas nunca importava `app.models`, então o
metadata ficava vazio e `alembic revision --autogenerate` gerava migration em
branco sem reclamar. Quem confiou no autogenerate saiu com arquivo vazio.

Os testes abaixo são estáticos de propósito: leem o código das migrations, não
sobem banco. Rodam em qualquer CI, sem serviço, e cobrem exatamente a classe de
defeito encontrada. A checagem de ponta a ponta contra Postgres real está no fim
do arquivo, pulada quando não há banco.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

import pytest

pytest.importorskip("sqlmodel")

VERSOES = Path(__file__).resolve().parents[1] / "alembic" / "versions"

pytestmark = pytest.mark.migration


def _fontes() -> dict[str, str]:
    return {f.name: f.read_text(encoding="utf-8") for f in VERSOES.glob("*.py")}


def _tabelas_criadas_por_migration() -> set[str]:
    criadas: set[str] = set()
    for src in _fontes().values():
        criadas |= set(re.findall(r"op\.create_table\(\s*[\"'](\w+)[\"']", src))
        criadas |= set(re.findall(r"CREATE TABLE (?:IF NOT EXISTS )?[\"']?(\w+)", src))
    return criadas


def _tabelas_do_modelo() -> set[str]:
    from sqlmodel import SQLModel

    import app.models  # noqa: F401  — registra tudo no metadata

    return set(SQLModel.metadata.tables)


def test_toda_tabela_de_modelo_nasce_de_alguma_migration():
    """Sem isto, metade do schema volta a existir só no `create_all` do boot."""
    faltando = sorted(_tabelas_do_modelo() - _tabelas_criadas_por_migration())
    assert not faltando, (
        f"tabelas que nenhuma migration cria (o banco só existe porque o boot roda create_all): {', '.join(faltando)}"
    )


def test_env_registra_os_modelos_no_metadata():
    """`target_metadata` vazio faz o autogenerate mentir em silêncio."""
    assert _tabelas_do_modelo(), "SQLModel.metadata vazio — app.models não foi importado"

    env = (VERSOES.parent / "env.py").read_text(encoding="utf-8")
    assert "import app.models" in env, (
        "alembic/env.py não importa app.models: o autogenerate volta a gerar migration em branco"
    )


def test_historico_tem_um_unico_head():
    fontes = _fontes()
    revisoes, pais = set(), set()
    for src in fontes.values():
        r = re.search(r"^revision(?::\s*str)?\s*=\s*[\"']([\w]+)[\"']", src, re.M)
        d = re.search(r"^down_revision(?::[^=]+)?\s*=\s*(?:[\"']([\w]+)[\"']|None)", src, re.M)
        if r:
            revisoes.add(r.group(1))
        if d and d.group(1):
            pais.add(d.group(1))
    heads = sorted(revisoes - pais)
    assert len(heads) == 1, f"histórico com mais de um head: {heads}"


def test_a_base_do_historico_cria_users():
    """A 001 cria `gym_memberships` com FK para `users`. Alguém tem que vir antes."""
    fontes = _fontes()
    base = None
    for nome, src in fontes.items():
        if re.search(r"^down_revision(?::[^=]+)?\s*=\s*None", src, re.M):
            assert base is None, f"mais de uma revisão base: {base} e {nome}"
            base = nome
    assert base is not None, "nenhuma revisão base"
    assert re.search(r"op\.create_table\(\s*[\"']users[\"']", fontes[base]), (
        f"a revisão base ({base}) não cria `users` — upgrade head quebra em banco vazio"
    )


@pytest.mark.skipif(
    not os.getenv("IRONLOG_TEST_DATABASE_URL_SYNC"),
    reason="precisa de um Postgres descartável em IRONLOG_TEST_DATABASE_URL_SYNC",
)
def test_upgrade_head_constroi_o_schema_em_banco_vazio():
    """A prova de ponta a ponta. Roda só quando há banco descartável apontado.

    O banco apontado é recriado do zero — nunca aponte para um banco com dado.
    """
    import subprocess
    import sys

    import sqlalchemy as sa

    url = os.environ["IRONLOG_TEST_DATABASE_URL_SYNC"]
    engine = sa.create_engine(url)
    with engine.begin() as conn:
        conn.execute(sa.text("DROP SCHEMA public CASCADE; CREATE SCHEMA public;"))

    # `alembic/env.py` conecta pela URL **async** (`settings.database_url`); a
    # sync só é usada no modo offline. Exportar apenas a sync deixava o alembic
    # cair no sqlite de desenvolvimento.
    url_async = re.sub(r"^postgresql(\+\w+)?://", "postgresql+asyncpg://", url)

    raiz = VERSOES.parents[1]
    # Pelo interpretador do teste, nao pelo PATH: fora do CI o `alembic` do
    # venv nao esta exportado e o teste falhava com `FileNotFoundError`, que nao
    # diz nada sobre migration nenhuma.
    resultado = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=raiz,
        env={**os.environ, "DATABASE_URL": url_async, "DATABASE_URL_SYNC": url},
        capture_output=True,
        text=True,
    )
    assert resultado.returncode == 0, resultado.stderr[-3000:]

    presentes = set(sa.inspect(engine).get_table_names())
    faltando = sorted(_tabelas_do_modelo() - presentes)
    assert not faltando, f"upgrade head terminou sem criar: {', '.join(faltando)}"
