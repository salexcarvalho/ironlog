"""IronLog — o texto do app dá para ler? (`PDR.md` NFR-032)

NFR-032: "Color contrast ratio — > 4.5:1 (WCAG AA)". A paleta está em
`IronBrandColors` e ninguém media nada: os tons foram escolhidos a olho e dois
ficaram abaixo do alvo justamente nos fundos mais claros da interface, que são
os cartões.

    textTertiary #808080   3.6:1 sobre surfaceElevated, 3.9:1 sobre surfaceCard
    error        #F44336   3.9:1 sobre surfaceElevated, 4.2:1 sobre surfaceCard

Os dois são usados como cor de texto e de ícone — nunca como preenchimento —,
então clarear não muda o contraste de nada escrito por cima deles.

Este teste calcula a razão pela fórmula da WCAG a partir dos tokens do Dart, e
falha se algum par cair abaixo do alvo. `textDisabled` fica de fora: a própria
WCAG 1.4.3 dispensa componente desabilitado.

Marcador `spec`: contrato entre o alvo escrito e a cor que o app usa.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

pytestmark = pytest.mark.spec

RAIZ_DO_REPO = Path(__file__).resolve().parents[2]
BRANDING = RAIZ_DO_REPO / "app" / "lib" / "core" / "branding" / "iron_branding.dart"

ALVO = 4.5

FUNDOS = ("background", "surface", "surfaceElevated", "surfaceCard")
FRENTES = ("textPrimary", "textSecondary", "textTertiary", "success", "warning", "error", "info")

#: Fora da conta, com o motivo.
DISPENSADOS = {
    "textDisabled": "WCAG 1.4.3 dispensa texto de componente desabilitado do contraste mínimo",
    "primary": "o laranja da marca aparece como preenchimento e como realce, não como corpo de texto",
}


def _cores() -> dict[str, str]:
    fonte = BRANDING.read_text(encoding="utf-8")
    return {
        nome: valor.upper() for nome, valor in re.findall(r"static const (\w+) = Color\(0xFF([0-9A-Fa-f]{6})\)", fonte)
    }


def _luminancia(cor: str) -> float:
    canais = [int(cor[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    linear = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in canais]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def _razao(frente: str, fundo: str) -> float:
    a, b = _luminancia(frente), _luminancia(fundo)
    return (max(a, b) + 0.05) / (min(a, b) + 0.05)


def test_a_paleta_ainda_declara_os_tokens_medidos():
    cores = _cores()
    faltando = [nome for nome in (*FUNDOS, *FRENTES) if nome not in cores]
    assert not faltando, f"token sumiu da paleta e o teste ficaria medindo o nada: {faltando}"


def test_todo_texto_passa_do_minimo_da_wcag():
    cores = _cores()
    abaixo = []
    for frente in FRENTES:
        for fundo in FUNDOS:
            razao = _razao(cores[frente], cores[fundo])
            if razao < ALVO:
                abaixo.append(f"{frente} sobre {fundo}: {razao:.1f}:1")
    assert not abaixo, "NFR-032 pede mais de 4.5:1 e estes pares não chegam lá:\n  " + "\n  ".join(abaixo)


def test_o_que_ficou_de_fora_tem_motivo():
    cores = _cores()
    for nome, motivo in DISPENSADOS.items():
        assert nome in cores, f"`{nome}` saiu da paleta e continua na lista de dispensados"
        assert len(motivo) > 30, f"o motivo de `{nome}` não explica nada"
    assert not set(DISPENSADOS) & set(FRENTES), "token dispensado e medido ao mesmo tempo"
