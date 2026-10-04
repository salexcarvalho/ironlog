"""IronLog — botão que não faz nada (`PDR.md` NFR-042 e afins).

Dois controles do app tinham `onPressed` vazio: apertar não produzia efeito
nenhum, e nada no projeto olhava para isso.

O pior estava na tela de assinatura: "Termos de Uso" e "Privacidade", os dois
com `// TODO: Navigate to ...` dentro do corpo vazio. É a tela onde as duas
lojas exigem os links, e onde NFR-042 pede a política de privacidade
"available in app". O outro era o sino de notificações na home, com a tela de
ajustes já pronta e aberta pelo perfil.

Este teste varre o app atrás de `onPressed: () {}` — com ou sem comentário
dentro — e falha em qualquer novo. Controle que ainda não tem destino deve ficar
escondido até ter, e não visível fingindo que funciona: foi o que os links de
documento passaram a fazer quando a URL não está configurada.

Marcador `spec`.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

pytestmark = pytest.mark.spec

RAIZ_DO_APP = Path(__file__).resolve().parents[2] / "app" / "lib"

#: `onPressed`/`onTap` cujo corpo ficou vazio depois de tirar os comentários.
CORPO_VAZIO = re.compile(r"on(?:Pressed|Tap|Changed):\s*\(\)\s*\{\s*\}")


def _sem_comentarios(texto: str) -> str:
    """Apaga linhas que são só comentário, preservando a numeração.

    Serve para dois casos ao mesmo tempo: o corpo cujo único conteúdo é um
    `// TODO` passa a contar como vazio, e uma prosa que *cite* `onPressed: () {}`
    — como a que explica esta correção no `home_screen.dart` — deixa de virar
    falso positivo. Só linhas inteiras: cortar `//` no meio da linha estragaria
    qualquer URL dentro de string.
    """
    return "\n".join("" if linha.lstrip().startswith("//") else linha for linha in texto.split("\n"))


#: Controle que pode ficar sem ação, e por quê.
PERMITIDOS: dict[str, str] = {}


def _controles_mortos() -> list[str]:
    achados = []
    for arquivo in sorted(RAIZ_DO_APP.rglob("*.dart")):
        texto = _sem_comentarios(arquivo.read_text(encoding="utf-8"))
        for encontrado in CORPO_VAZIO.finditer(texto):
            linha = texto[: encontrado.start()].count("\n") + 1
            achados.append(f"{arquivo.relative_to(RAIZ_DO_APP)}:{linha}")
    return achados


def test_o_app_nao_tem_botao_que_nao_faz_nada():
    mortos = [c for c in _controles_mortos() if c not in PERMITIDOS]
    assert not mortos, (
        "controle com ação vazia — apertar não faz nada:\n  "
        + "\n  ".join(mortos)
        + "\n\nLigue a ação, esconda o controle enquanto não houver destino, "
        "ou registre em PERMITIDOS com o motivo."
    )


def test_a_lista_de_permitidos_nao_esta_velha():
    mortos = set(_controles_mortos())
    resolvidos = sorted(set(PERMITIDOS) - mortos)
    assert not resolvidos, f"já têm ação e continuam em PERMITIDOS: {resolvidos}"


def test_a_varredura_enxerga_o_padrao_que_procura():
    """Sem isto, um regex quebrado passaria como 'nenhum botão morto'."""
    assert CORPO_VAZIO.search("onPressed: () {}")
    assert CORPO_VAZIO.search(_sem_comentarios("onPressed: () {\n  // TODO: Navigate to terms\n}"))
    assert not CORPO_VAZIO.search("onPressed: () => _abrirDocumento(url)")
    # Comentário que cita o padrão não conta como controle morto.
    assert not CORPO_VAZIO.search(_sem_comentarios("  // tinha `onPressed: () {}` aqui"))
