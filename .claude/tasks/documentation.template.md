# Task: Documentação — [TÍTULO]

> Seguir regras de [`../agents/documentation-agent.md`](../agents/documentation-agent.md).

## O que documentar
[Feature, mudança de comportamento, decisão técnica]

## Onde
- [ ] README do sub-projeto (`api/README.md`, `app/README.md`, `dashboard/README.md` ou raiz)
- [ ] `docs/` — qual arquivo
- [ ] `.claude/context/` — decisions.md / risks.md / glossary.md
- [ ] ADR formal em `docs/decisions/`

## Regras
- Nunca inventar comando — apenas documentar comandos verificados e executados.
- Nunca incluir valor de secret ou `.env`.
- Verificar código-fonte antes de documentar comportamento.
- Exemplos concretos, não descrições abstratas.

## Validação
- [ ] Comandos documentados testados e funcionam
- [ ] Nenhum secret exposto
- [ ] Links internos funcionam
