"""IronLog API — o dashboard chama rota que a API não serve?

Nada no projeto conferia isso. O dashboard é um cliente separado, com build
próprio: uma rota renomeada ou nunca construída não quebra compilação nenhuma —
quebra a tela, em produção, com 404.

Foi assim que a aba de Desafios da tela de gamificação foi parar em produção
chamando três rotas que não existem. O `API_PLAN.md` especifica desafios em três
linhas, sem schema e sem regra de pontuação, e nenhuma das rotas foi construída;
a tela foi, com o contrato inteiro definido no TypeScript.

O teste lê as chamadas a `api.<verbo>('/caminho')` do código do dashboard e
confere contra o OpenAPI da app. Chamada sem rota precisa estar em `SEM_ROTA`,
com o motivo — o que não estiver derruba o teste.

O app Flutter fica de fora de propósito: lá os caminhos de API e os do
`go_router` são a mesma forma de string (`'/home'`, `'/consultations'`), e
separar os dois por regex daria falso positivo. Cobrir o app pede um cliente
HTTP com os caminhos declarados em um lugar só.

Marcador `client`: contrato entre o cliente web e a API.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

pytest.importorskip("sqlmodel")

from app.main import app

pytestmark = pytest.mark.client

RAIZ_DO_REPO = Path(__file__).resolve().parents[2]
FONTES_DO_DASHBOARD = RAIZ_DO_REPO / "dashboard" / "src"

#: Gerado a partir do OpenAPI: bateria consigo mesmo e não prova nada.
IGNORADOS = {"api-schema.d.ts"}

CHAMADA = re.compile(
    r"""\.(get|post|put|patch|delete)\s*(?:<[^>]*>)?\(\s*[`'"](/[^`'"]*)""",
    re.IGNORECASE,
)

#: Chamada do dashboard sem rota correspondente. O motivo importa mais que a
#: lista: sem ele, isto vira um jeito de calar o teste.
SEM_ROTA = {
    "GET /management/gamification/challenges": "desafios nunca construídos — a tela foi, a rota não",
    "POST /management/gamification/challenges": "desafios nunca construídos — a tela foi, a rota não",
    "PATCH /management/gamification/challenges/{}": "desafios nunca construídos — a tela foi, a rota não",
}


def _normalizar(caminho: str) -> str:
    caminho = caminho.split("?")[0]
    caminho = re.sub(r"\$\{[^}]*\}", "{}", caminho)
    caminho = re.sub(r"\{[^}]*\}", "{}", caminho)
    caminho = caminho.rstrip("/") or "/"
    return caminho if caminho.startswith("/api/v1") else "/api/v1" + caminho


def _chamadas_do_dashboard() -> set[tuple[str, str]]:
    encontradas = set()
    for arquivo in FONTES_DO_DASHBOARD.rglob("*.ts*"):
        if arquivo.name in IGNORADOS:
            continue
        for metodo, caminho in CHAMADA.findall(arquivo.read_text(encoding="utf-8")):
            encontradas.add((metodo.upper(), caminho))
    return encontradas


def _rotas_da_api() -> set[tuple[str, str]]:
    return {
        (metodo.upper(), _normalizar(caminho))
        for caminho, operacoes in app.openapi()["paths"].items()
        for metodo in operacoes
        if metodo.upper() in ("GET", "POST", "PUT", "PATCH", "DELETE")
    }


def _chave(metodo: str, caminho: str) -> str:
    return f"{metodo} {_normalizar(caminho).removeprefix('/api/v1')}"


@pytest.mark.skipif(not FONTES_DO_DASHBOARD.is_dir(), reason="dashboard ausente neste checkout")
def test_a_extracao_encontra_chamadas():
    """Guarda do próprio teste: regex que não casa nada faria tudo passar."""
    chamadas = _chamadas_do_dashboard()
    assert len(chamadas) >= 40, f"só {len(chamadas)} chamadas extraídas — o cliente do dashboard mudou?"


@pytest.mark.skipif(not FONTES_DO_DASHBOARD.is_dir(), reason="dashboard ausente neste checkout")
def test_toda_chamada_do_dashboard_tem_rota():
    vivas = _rotas_da_api()
    orfas = []
    for metodo, caminho in sorted(_chamadas_do_dashboard()):
        if (metodo, _normalizar(caminho)) in vivas:
            continue
        if _chave(metodo, caminho) in SEM_ROTA:
            continue
        orfas.append(f"{metodo} {caminho}")

    assert not orfas, (
        "o dashboard chama rotas que a API não serve — isso é 404 na tela:\n  "
        + "\n  ".join(orfas)
        + "\n\nConstrua a rota, corrija a chamada, ou registre em SEM_ROTA com o motivo."
    )


@pytest.mark.skipif(not FONTES_DO_DASHBOARD.is_dir(), reason="dashboard ausente neste checkout")
def test_o_inventario_nao_esta_velho():
    """Rota construída e esquecida na lista faz a lista mentir."""
    vivas = _rotas_da_api()
    ja_existem = []
    for entrada in SEM_ROTA:
        metodo, caminho = entrada.split(" ", 1)
        if (metodo, _normalizar(caminho)) in vivas:
            ja_existem.append(entrada)
    assert not ja_existem, f"listadas como sem rota, mas a API já serve: {ja_existem}"


@pytest.mark.skipif(not FONTES_DO_DASHBOARD.is_dir(), reason="dashboard ausente neste checkout")
def test_toda_entrada_tem_motivo():
    mudas = [rota for rota, motivo in SEM_ROTA.items() if not motivo or len(motivo) < 10]
    assert not mudas, f"sem motivo registrado: {mudas}"
