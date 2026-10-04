"""IronLog — a conquista desbloqueia no que ela promete? (`PDR.md` FR-064/066)

FR-064: "Achievements unlock automatically — based on defined conditions".
FR-066: "Achievement screen shows locked/unlocked — 10 initial achievements".

As condições estão definidas, e num lugar só: a própria descrição que o usuário
lê na tela ("Guerreiro — complete 500 treinos"). O catálogo tem 30 conquistas
(bem acima das 10 que o FR-066 pede) e vive em `AppDatabase._achievementData`;
quem desbloqueia é `_codesEarned`, no repositório de gamificação. Nada ligava um
ao outro, e os dois divergiram em 11 das 17 regras existentes — sempre para
baixo:

    Guerreiro     "complete 500 treinos"           saía com 50
    Imortal       "complete 1000 treinos"          saía com 365
    Imparável     "sequência de 90 dias"           saía com 60
    Lenda         "sequência de 365 dias"          saía com 100
    Meia Tonelada "levante 500kg em um único treino" lia volume acumulado da vida
    Relâmpago     "menos de 15 minutos"            saía com 20
    Explorador    "20 exercícios diferentes"       saía com 10

As de volume eram as piores: liam `stats.totalVolumeKg`, o acumulado de todos os
treinos, quando as quatro descrições dizem "em um único treino". Qualquer pessoa
passava dos 500kg no segundo treino e ganhava a medalha de levantar meia tonelada
de uma vez.

Além disso, 13 conquistas do catálogo não têm regra nenhuma: aparecem na tela
como bloqueadas e não há caminho para desbloquear. Ficam no inventário abaixo,
cada uma com o motivo — entrada sem motivo, ou motivo que envelheceu, derruba o
teste.

O teste é de texto: lê o Dart e compara número de descrição com número de regra.
Mora na suíte da API porque é a única que roda nesta máquina — não há Flutter
instalado aqui e o CI está suspenso.

Marcador `spec`: contrato entre o que a tela promete e o que o código faz.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

pytestmark = pytest.mark.spec

RAIZ_DO_REPO = Path(__file__).resolve().parents[2]
BANCO_DART = RAIZ_DO_REPO / "app" / "lib" / "shared" / "database" / "app_database.dart"
REPOSITORIO_DART = (
    RAIZ_DO_REPO
    / "app"
    / "lib"
    / "features"
    / "gamification"
    / "data"
    / "repositories"
    / "gamification_repository_impl.dart"
)

#: Conquista no catálogo que nenhuma regra concede, e por quê. A tela mostra
#: todas como bloqueadas, então cada uma aqui é uma medalha inalcançável.
SEM_REGRA: dict[str, str] = {
    "iron_supina": "precisa de carga por exercício específico; `_codesEarned` só recebe o total do treino",
    "titan_squat": "precisa de carga por exercício: exige reconhecer o agachamento entre os exercícios do treino",
    "diamond_deadlift": "precisa de carga por exercício: exige reconhecer o levantamento terra entre os exercícios",
    "pr_hunter": "conta recordes pessoais, que o app ainda não registra como evento",
    "pr_master": "conta recordes pessoais como `pr_hunter`, e o app não os registra",
    "machine": "'30 treinos em um mês' pede histórico por mês; a regra só vê a sessão atual e os totais",
    "consistent": "'4x por semana durante 1 mês' pede contagem semanal, e a regra lia sequência de 14 dias",
    "early_bird": "depende da hora de início do treino; derivável de `session.startedAt`, ainda não escrito",
    "night_owl": "depende da hora de início do treino, como `early_bird`; ainda não escrito",
    "weekend_warrior": "depende do dia da semana de `session.startedAt`, ainda não escrito",
    "holiday_hero": "exige calendário de feriados, que o app não tem",
    "new_year_new_me": "primeiro treino do ano pede histórico do ano; a regra não recebe isso",
    "loyalist": "'use o app por 6 meses' pede data de instalação, que não está no perfil local",
    "ambassador": "'compartilhe 10 treinos' pede contador de compartilhamentos, que não é persistido",
}

#: Conquista cuja descrição não tem número para comparar.
SEM_NUMERO: dict[str, str] = {
    "first_step": "'seu primeiro treino' — a regra usa >= 1, que é o mesmo",
}

#: As quatro que falam em "um único treino" leem o volume da sessão; a de volume
#: acumulado lê o total. Foi exatamente aqui que as duas coisas se confundiram.
FONTE_DE_VOLUME = {
    "half_ton": "volumeDoTreino",
    "one_ton": "volumeDoTreino",
    "two_tons": "volumeDoTreino",
    "truck": "volumeDoTreino",
    "mountain": "stats.totalVolumeKg",
}


def _catalogo() -> dict[str, str]:
    """Código da conquista -> descrição mostrada na tela."""
    fonte = BANCO_DART.read_text(encoding="utf-8")
    bloco = fonte[fonte.index("_achievementData = [") :]
    bloco = bloco[: bloco.index("\n  ];")]
    entradas = re.findall(r"_SeedAch\(\s*'([^']+)',\s*'([^']+)',\s*'([^']+)',\s*'([^']+)'", bloco)
    return {codigo: descricao for _, codigo, _, descricao in entradas}


def _regras() -> dict[str, str]:
    """Código da conquista -> condição escrita no `if`."""
    fonte = REPOSITORIO_DART.read_text(encoding="utf-8")
    corpo = fonte[fonte.index("_codesEarned") :]
    return {
        codigo: condicao
        for condicao, codigo in re.findall(r"if \(([^)]*(?:\)[^)]*)*?)\) earned\.add\('([^']+)'\)", corpo)
    }


def _numero(texto: str) -> int | None:
    achados = re.findall(r"\d+", texto)
    return int(achados[0]) if achados else None


def _numeros(texto: str) -> set[int]:
    """Todos os números da condição.

    Comparar só com o primeiro não serve: `minutes > 0 && minutes < 15` começa
    com o zero da guarda, e o número que importa é o segundo.
    """
    return {int(n) for n in re.findall(r"\d+", texto)}


def test_o_catalogo_tem_pelo_menos_as_dez_iniciais():
    """FR-066 pede 10; o app traz 30."""
    assert len(_catalogo()) >= 10


def test_todo_numero_prometido_e_o_numero_da_regra():
    """O que a descrição diz é o que desbloqueia."""
    catalogo, regras = _catalogo(), _regras()
    divergentes = []
    for codigo, condicao in regras.items():
        if codigo in SEM_NUMERO:
            continue
        prometido = _numero(catalogo[codigo])
        if prometido is None:
            divergentes.append(f"{codigo}: descrição sem número e fora de SEM_NUMERO")
            continue
        if prometido not in _numeros(condicao):
            divergentes.append(f"{codigo}: a tela promete {prometido} e a regra usa `{condicao.strip()}`")
    assert not divergentes, "conquista desbloqueia em número diferente do que promete:\n  " + "\n  ".join(divergentes)


def test_volume_de_um_treino_nao_e_volume_de_uma_vida():
    """ "Levante 500kg em um único treino" não pode ler o acumulado."""
    regras = _regras()
    for codigo, esperado in FONTE_DE_VOLUME.items():
        condicao = regras.get(codigo)
        assert condicao is not None, f"`{codigo}` perdeu a regra"
        assert esperado in condicao, f"`{codigo}` deveria olhar `{esperado}` e olha `{condicao.strip()}`"


def test_conquista_sem_regra_esta_no_inventario_com_motivo():
    """Medalha que nunca desbloqueia precisa estar declarada, não escondida."""
    catalogo, regras = _catalogo(), _regras()
    orfas = sorted(set(catalogo) - set(regras) - set(SEM_REGRA))
    assert not orfas, (
        f"{len(orfas)} conquista(s) sem regra e fora do inventário: {orfas}.\n"
        "Escreva a regra ou registre em SEM_REGRA com o motivo."
    )


def test_o_inventario_nao_esta_velho():
    catalogo, regras = _catalogo(), _regras()
    ganharam_regra = sorted(set(SEM_REGRA) & set(regras))
    assert not ganharam_regra, f"já desbloqueiam e continuam em SEM_REGRA: {ganharam_regra}"

    sumiram = sorted(set(SEM_REGRA) - set(catalogo))
    assert not sumiram, f"saíram do catálogo e continuam em SEM_REGRA: {sumiram}"

    for codigo, motivo in SEM_REGRA.items():
        assert len(motivo) > 20, f"o motivo de `{codigo}` não explica nada"


def test_toda_regra_aponta_para_conquista_existente():
    """Regra para código fora do catálogo desbloqueia o vazio."""
    catalogo, regras = _catalogo(), _regras()
    fantasmas = sorted(set(regras) - set(catalogo))
    assert not fantasmas, f"regra sem conquista no catálogo: {fantasmas}"
