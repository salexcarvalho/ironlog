"""IronLog — o aviso que o usuário aceita bate com o que a especificação exige?

`PDR.md` FR-082 pede "Disclaimer text matches required wording — exact text
verified in QA". Até 06/09/2026 não havia contra o que verificar: o critério
falava em texto exato e o texto não estava escrito em especificação nenhuma.
Ficava só no Dart, onde nada o comparava com nada.

E o texto tinha ficado errado. A última frase prometia que "os dados são
armazenados localmente no seu dispositivo" enquanto o app, no plano Premium,
sobe os treinos ao fim de cada sessão (`CloudBackupService.enviarPendentes`) e
manda nome e e-mail para o servidor já no cadastro. Consentimento que descreve
errado o tratamento do dado não vale como consentimento — e é o aviso do
onboarding, que o usuário tem de aceitar para entrar (FR-080).

O teste vive aqui, na suíte da API, porque é a única que roda nesta máquina:
não há Flutter instalado e o CI está suspenso. Ele lê texto, não compila Dart,
então o custo de morar aqui é zero. Mesmo motivo de `test_contrato_do_app.py`.

Marcador `spec`: contrato entre documento e código.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

pytestmark = pytest.mark.spec

RAIZ_DO_REPO = Path(__file__).resolve().parents[2]
BRANDING_DART = RAIZ_DO_REPO / "app" / "lib" / "core" / "branding" / "iron_branding.dart"
PDR = RAIZ_DO_REPO / "PDR.md"


def _juntar_literais(trecho: str) -> str:
    """Dart concatena literais adjacentes; aqui eles viram uma frase só."""
    pedacos = re.findall(r"'([^']*)'", trecho)
    return re.sub(r"\s+", " ", "".join(pedacos)).strip()


def _aviso_do_codigo(nome_do_simbolo: str) -> str:
    """Pega do primeiro literal do símbolo até o `;` que fecha a expressão.

    Começar no nome e parar no primeiro `;` não serve: o corpo da função tem um
    `final name = _cleanName(appName);` antes do `return`, e a fatia vinha sem
    literal nenhum — o teste comparava string vazia e falhava por engano.
    """
    fonte = BRANDING_DART.read_text(encoding="utf-8")
    inicio = fonte.index(nome_do_simbolo)
    primeira_aspa = fonte.index("'", inicio)
    fim = fonte.index(";", primeira_aspa)
    return _juntar_literais(fonte[primeira_aspa:fim])


def _aviso_da_especificacao() -> str:
    texto = PDR.read_text(encoding="utf-8")
    marcador = "**Texto exigido (FR-082).**"
    assert marcador in texto, "PDR.md perdeu o texto exigido pelo FR-082 — não há contra o que verificar"
    depois = texto[texto.index(marcador) :]
    linhas = [linha[2:].strip() for linha in depois.splitlines() if linha.startswith("> ")]
    assert linhas, "o bloco de citação com o texto do aviso sumiu do PDR.md"
    return re.sub(r"\s+", " ", " ".join(linhas)).strip()


def _sem_o_nome_do_app(frase: str) -> str:
    """`{app}` no documento, `$name`/`$appName` no Dart: mesma lacuna."""
    return re.sub(r"\{app\}|\$name|\$appName", "«app»", frase)


def test_o_aviso_do_onboarding_bate_com_o_pdr():
    do_codigo = _sem_o_nome_do_app(_aviso_do_codigo("disclaimerLongFor"))
    do_documento = _sem_o_nome_do_app(_aviso_da_especificacao())
    assert do_codigo == do_documento, (
        "o aviso aceito no onboarding divergiu do texto exigido no PDR.md §4.9.\n"
        f"código:    {do_codigo}\n"
        f"documento: {do_documento}"
    )


def test_a_versao_constante_nao_fica_para_tras():
    """`disclaimerLong` duplica o texto para quem não passa nome de academia."""
    assert _sem_o_nome_do_app(_aviso_do_codigo("disclaimerLong ")) == _sem_o_nome_do_app(
        _aviso_do_codigo("disclaimerLongFor")
    ), "as duas cópias do aviso no `iron_branding.dart` divergiram"


def test_o_aviso_nao_promete_que_o_dado_fica_no_aparelho():
    """A promessa que quebrou quando o backup em nuvem entrou no ar.

    O app envia treino para a API (`CloudBackupService`), então qualquer frase
    que diga que o dado fica só no aparelho volta a ser falsa.
    """
    aviso = _aviso_do_codigo("disclaimerLongFor").lower()
    for promessa in ("armazenados localmente", "apenas no seu dispositivo", "somente no aparelho"):
        assert promessa not in aviso, f"o aviso voltou a prometer armazenamento local: «{promessa}»"
