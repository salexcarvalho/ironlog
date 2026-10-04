# Workflow: Revisar Código

Skill detalhado: [`../skills/code-review/SKILL.md`](../skills/code-review/SKILL.md). Hook de apoio: [`../hooks/code-review.md`](../hooks/code-review.md). Prompt pronto: [`../prompts/code-review.md`](../prompts/code-review.md).

Resumo dos passos:
1. Verificar padrões — [`../context/conventions.md`](../context/conventions.md).
2. Verificar lógica — bugs, edge cases.
3. Verificar segurança — secrets, tenant scope, input validation (ver [`../hooks/security-check.md`](../hooks/security-check.md)).
4. Verificar testes — existem? cobrem erro?
5. Verificar qualidade — duplicação, complexidade.
6. Verificar impacto — breaking change de API contract?
7. Saída no formato BLOCKERS / WARNINGS / SUGGESTIONS / APPROVED-BLOCKED.
