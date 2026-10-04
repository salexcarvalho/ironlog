# Workflow: Criar Feature

1. **Entender** — ler [`../../AGENTS.md`](../../AGENTS.md), [`../context/context.md`](../context/context.md), e a spec em [`../../specs/features/`](../../specs/features/) (criar a partir de [`../../specs/template.spec.md`](../../specs/template.spec.md) se não existir — ver [`../agents/product-agent.md`](../agents/product-agent.md)).
2. **Planejar** — identificar sub-projetos afetados (api/dashboard/app), arquivos a criar/alterar, impacto em contrato de API.
3. **Implementar** — seguir o agente especializado por camada: [backend-agent](../agents/backend-agent.md), [frontend-agent](../agents/frontend-agent.md), [database-agent](../agents/database-agent.md), [api-agent](../agents/api-agent.md). Mudanças pequenas, rastreáveis, testáveis.
4. **Validar** — rodar comandos de [`../commands/test.md`](../commands/test.md) e [`../commands/lint.md`](../commands/lint.md) para cada sub-projeto tocado.
5. **Documentar** — atualizar spec para `Status: Implemented`, registrar decisão relevante em [`../context/decisions.md`](../context/decisions.md) se houve trade-off arquitetural.
6. **Reportar** — se a feature for significativa, registrar resultado em [`../../results/`](../../results/) usando [`../../results/result-template.md`](../../results/result-template.md).

Usar prompt pronto: [`../prompts/feature.md`](../prompts/feature.md).
