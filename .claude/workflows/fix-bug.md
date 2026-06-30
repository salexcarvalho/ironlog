# Workflow: Corrigir Bug

1. **Reproduzir** — confirmar o comportamento incorreto antes de alterar código. Identificar sub-projeto (api/dashboard/app) e arquivo provável.
2. **Investigar causa raiz** — não aplicar workaround superficial. Ver [`../prompts/debug.md`](../prompts/debug.md).
3. **Checar riscos relacionados** — consultar [`../context/risks.md`](../context/risks.md): o bug está ligado a um risco já conhecido (ex: tenant isolation, CORS)?
4. **Corrigir** — mudança mínima e cirúrgica. Se a correção tocar área sensível (ver [`../permissions.md`](../permissions.md)), declarar isso antes de prosseguir.
5. **Adicionar teste de regressão** — cobrir o caso que causou o bug. Ver [`../agents/qa-agent.md`](../agents/qa-agent.md).
6. **Validar** — [`../commands/test.md`](../commands/test.md) + [`../commands/lint.md`](../commands/lint.md) no sub-projeto afetado.
7. **Reportar** — se o bug era crítico (segurança, tenant leakage, perda de dados), registrar em [`../../results/`](../../results/).
