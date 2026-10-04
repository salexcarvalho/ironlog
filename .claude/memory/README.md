# Memory — Índice de memória operacional

Esta pasta não duplica conteúdo — aponta para onde o histórico operacional do projeto já é mantido.

| Tipo de memória | Onde está | Propósito |
|---|---|---|
| Decisões técnicas (ADRs) | [`../context/decisions.md`](../context/decisions.md) | O que foi decidido e por quê |
| Riscos conhecidos | [`../context/risks.md`](../context/risks.md) | O que pode quebrar e mitigação |
| Sessões de trabalho com agentes | [`../../sessions/`](../../sessions/) | Continuidade entre sessões, auditoria do que foi alterado por IA |
| Resultados de reviews/audits | [`../../results/`](../../results/) | Histórico de code review, security audit, quality gate, architecture review |

## Quando registrar

- **Nova sessão relevante**: criar arquivo em `sessions/` a partir de [`../../sessions/session-template.md`](../../sessions/session-template.md).
- **Review/audit significativo**: criar arquivo em `results/` a partir de [`../../results/result-template.md`](../../results/result-template.md).
- **Decisão arquitetural**: adicionar entrada em `context/decisions.md` no formato ADR já estabelecido.
- **Risco novo identificado**: adicionar entrada em `context/risks.md` com severidade.

Convenção de nomes: `YYYY-MM-DD-tipo-descricao.md` em ambas as pastas.
