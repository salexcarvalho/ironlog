"""IronLog API — Status de consulta: normalização e mapa reverso.

`ConsultationModel.status` guarda o valor cru. Existem apelidos históricos —
`active`, `accepted`, `in_progress`, `requested`, `new`, `done`, `closed`,
`canceled`, `declined` — e é por isso que a normalização existe: a resposta da
API sempre devolve o canônico.

O problema é que a normalização só era aplicada de um lado. Havia duas cópias
idênticas de `_normalize_consultation_status` (`routers/consultations.py` e
`routers/management.py`) e **onze** comparações diretas na coluna, cada uma com
a própria lista de apelidos escrita à mão, todas incompletas:

| Comparação                                | Faltava                                   |
|-------------------------------------------|-------------------------------------------|
| `.in_(["confirmed", "active"])` (6 vezes) | `accepted`, `in_progress`                 |
| `== "cancelled"`                          | `canceled`, `declined`                    |
| `.in_(["pending", "confirmed", "active"])`| `requested`, `new`, `accepted`, `in_progress` |
| `== normalized_filter` (2 vezes)          | todos os apelidos                         |

O efeito visível: `GET /consultations` mostra `completed` na listagem (valor
normalizado) e, ao filtrar por `status=completed`, a mesma linha some — porque a
consulta compara a coluna crua, onde está `done`. Vale igual para `cancelled`
contra `canceled`/`declined` e para `pending` contra `requested`/`new`. Nas
métricas de gestão, cancelamento gravado como `declined` não entrava na contagem
de cancelados.

As duas direções saem da mesma tabela aqui, então não há como divergirem.
"""

from __future__ import annotations

#: Status canônicos — o que a API devolve e o que o dashboard entende.
CANONICAL_CONSULTATION_STATUSES: frozenset[str] = frozenset({"pending", "confirmed", "completed", "cancelled"})

#: Apelidos históricos gravados na coluna, por canônico. Fonte única das duas
#: direções: `normalize_consultation_status` lê daqui, `raw_consultation_statuses` também.
_ALIASES: dict[str, frozenset[str]] = {
    "confirmed": frozenset({"active", "accepted", "in_progress"}),
    "pending": frozenset({"requested", "new"}),
    "completed": frozenset({"done", "closed"}),
    "cancelled": frozenset({"canceled", "declined"}),
}

_CANONICAL_BY_ALIAS: dict[str, str] = {alias: canonico for canonico, apelidos in _ALIASES.items() for alias in apelidos}

#: Quando o valor não bate com nada. Mantém o comportamento anterior: uma
#: consulta com status desconhecido aparece como pendente, não some.
FALLBACK_STATUS = "pending"


def normalize_consultation_status(status_value: str | None) -> str:
    """Devolve o status canônico para um valor cru da coluna ou de um filtro."""
    status = (status_value or "").strip().lower()
    if status in _CANONICAL_BY_ALIAS:
        return _CANONICAL_BY_ALIAS[status]
    if status in CANONICAL_CONSULTATION_STATUSES:
        return status
    return FALLBACK_STATUS


def raw_consultation_statuses(*canonical_statuses: str) -> list[str]:
    """Todos os valores crus que normalizam para os canônicos dados.

    Use isto em `ConsultationModel.status.in_(...)`. Comparar a coluna com o
    canônico direto deixa de fora toda linha gravada com apelido.
    """
    valores: set[str] = set()
    for canonico in canonical_statuses:
        normalizado = normalize_consultation_status(canonico)
        valores.add(normalizado)
        valores.update(_ALIASES.get(normalizado, frozenset()))
    return sorted(valores)
