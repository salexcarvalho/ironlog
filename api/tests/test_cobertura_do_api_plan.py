"""IronLog API — o que o `API_PLAN.md` declara existe mesmo?

O plano de API lista cada rota num cabeçalho `#### \\`METODO /caminho\\``. Nada
no projeto conferia essa lista contra a API que sobe: rota especificada podia
nunca ter sido escrita, e rota escrita podia estar num caminho diferente do
especificado — os dois aconteceram e ninguém percebeu.

`POST /api/v1/ai/generate-workout-plan` virou `/ai/workout-plan/generate`, e as
três rotas de `/professionals` do marketplace vivem sob `/marketplace/`. Os
clientes chamam o caminho real, então nada quebra em produção; o que quebra é a
confiança no documento.

Este arquivo é o inventário. Rota que a spec pede e a API não tem precisa estar
em `NAO_CONSTRUIDAS`, com o motivo escrito. Caminho que divergiu precisa estar
em `CAMINHO_DIVERGENTE`, apontando para o real. O que não estiver em nenhuma das
duas listas derruba o teste — que é como a divergência deixa de ser silenciosa.

As listas encolhem quando a rota é construída ou o documento é corrigido. Não
crescem sem alguém escrever o porquê.

Marcador `spec`: cobertura do que foi especificado.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

pytest.importorskip("sqlmodel")

from app.main import app

pytestmark = pytest.mark.spec

RAIZ_DO_REPO = Path(__file__).resolve().parents[2]
API_PLAN = RAIZ_DO_REPO / "API_PLAN.md"

METODOS = ("GET", "POST", "PUT", "PATCH", "DELETE")

#: Rotas que o `API_PLAN.md` especifica e a API não expõe. O motivo importa
#: mais que a lista: sem ele, isto vira um jeito de calar o teste.
NAO_CONSTRUIDAS = {
    # §9 — sete rotas de IA especificadas, uma construída (em outro caminho,
    # ver CAMINHO_DIVERGENTE). As seis abaixo dependem de decisão de produto
    # sobre custo por chamada e sobre o que pode ser enviado ao provedor.
    "GET /api/v1/ai/weekly-insights": "IA não implementada",
    "POST /api/v1/ai/analyze-form": "IA não implementada — envia foto do usuário ao provedor",
    "POST /api/v1/ai/chat": "IA não implementada",
    "POST /api/v1/ai/detect-plateau": "IA não implementada",
    "POST /api/v1/ai/smart-log-exercise": "IA não implementada",
    "POST /api/v1/ai/suggest-progression": "IA não implementada",
    # Desafios: não existe modelo de dados. Construir a rota exige a tabela
    # antes, e a spec não define regra de pontuação nem de encerramento.
    "GET /api/v1/challenges": "sem modelo de dados",
    "GET /api/v1/challenges/:id/leaderboard": "sem modelo de dados",
    "POST /api/v1/challenges/:id/join": "sem modelo de dados",
    # Pagamentos: bloqueado na escolha do provedor. `POST /payments/webhook`
    # não pode ser escrito sem saber o formato e a assinatura de quem chama.
    "GET /api/v1/payments/invoices": "bloqueado — provedor de pagamento não escolhido",
    "POST /api/v1/payments/checkout-session": "bloqueado — provedor de pagamento não escolhido",
    "POST /api/v1/payments/webhook": "bloqueado — provedor de pagamento não escolhido",
    "POST /api/v1/professionals/:id/contract": "bloqueado — depende do fluxo de cobrança",
    # Conquistas: o catálogo de achievements não está definido em lugar nenhum.
    "GET /api/v1/gamification/achievements": "bloqueado — catálogo de conquistas não definido",
}

#: Rota construída em caminho diferente do especificado. Chave é o que o
#: documento diz; valor é o que a API serve. Os clientes chamam o valor.
CAMINHO_DIVERGENTE = {
    "POST /api/v1/ai/generate-workout-plan": "POST /api/v1/ai/workout-plan/generate",
    "GET /api/v1/professionals": "GET /api/v1/marketplace/professionals",
    "GET /api/v1/professionals/:id": "GET /api/v1/marketplace/professionals/{professional_id}",
    "GET /api/v1/professionals/:id/reviews": "GET /api/v1/marketplace/professionals/{professional_id}/reviews",
}


def _normalizar(caminho: str) -> str:
    """Apaga o nome do parâmetro e a query string.

    A spec escreve `:id`, o FastAPI escreve `{template_id}`. Comparar o nome
    daria 18 divergências que são só de escrita.
    """
    caminho = caminho.split("?")[0]
    caminho = re.sub(r":[A-Za-z_][A-Za-z0-9_]*", "{}", caminho)
    caminho = re.sub(r"\{[^}]*\}", "{}", caminho)
    return caminho.rstrip("/") or "/"


def _chave(linha: str) -> str:
    metodo, caminho = linha.split(" ", 1)
    return f"{metodo} {_normalizar(caminho)}"


def _rotas_do_api_plan() -> list[str]:
    texto = API_PLAN.read_text(encoding="utf-8")
    padrao = re.compile(r"^#### `(" + "|".join(METODOS) + r") ([^`]+)`", re.MULTILINE)
    return sorted({f"{m} {c.strip()}" for m, c in padrao.findall(texto)})


def _rotas_da_api() -> set[str]:
    vivas = set()
    for caminho, operacoes in app.openapi()["paths"].items():
        for metodo in operacoes:
            if metodo.upper() in METODOS:
                vivas.add(f"{metodo.upper()} {_normalizar(caminho)}")
    return vivas


def test_o_api_plan_ainda_e_legivel():
    """Guarda do próprio teste: regex que não casa nada faria tudo passar."""
    assert API_PLAN.is_file(), f"{API_PLAN} sumiu"
    rotas = _rotas_do_api_plan()
    assert len(rotas) >= 60, f"só {len(rotas)} rotas extraídas — o formato do documento mudou?"


def test_toda_rota_da_spec_existe_ou_esta_inventariada():
    """Rota especificada que não existe e não está na lista derruba isto."""
    vivas = _rotas_da_api()
    orfas = []
    for linha in _rotas_do_api_plan():
        if _chave(linha) in vivas:
            continue
        if linha in NAO_CONSTRUIDAS or linha in CAMINHO_DIVERGENTE:
            continue
        orfas.append(linha)

    assert not orfas, (
        "rotas do API_PLAN.md sem correspondente na API e fora do inventário:\n  "
        + "\n  ".join(orfas)
        + "\n\nConstrua a rota, corrija o documento, ou registre em NAO_CONSTRUIDAS "
        "com o motivo."
    )


def test_o_inventario_de_nao_construidas_nao_esta_velho():
    """Rota construída e esquecida na lista faz a lista mentir."""
    vivas = _rotas_da_api()
    ja_existem = [linha for linha in NAO_CONSTRUIDAS if _chave(linha) in vivas]
    assert not ja_existem, "listadas como não construídas, mas a API já serve:\n  " + "\n  ".join(sorted(ja_existem))


def test_todo_caminho_divergente_aponta_para_rota_viva():
    """Se o destino sumir, a divergência vira rota morta em silêncio."""
    vivas = _rotas_da_api()
    quebrados = {origem: destino for origem, destino in CAMINHO_DIVERGENTE.items() if _chave(destino) not in vivas}
    assert not quebrados, f"destino não existe mais na API: {quebrados}"


def test_toda_nao_construida_tem_motivo():
    """Sem motivo escrito, a lista vira um jeito de calar o teste."""
    mudas = [rota for rota, motivo in NAO_CONSTRUIDAS.items() if not motivo or len(motivo) < 10]
    assert not mudas, f"sem motivo registrado: {mudas}"
