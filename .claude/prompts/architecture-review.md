# Prompt: Revisão de Arquitetura

Use este prompt para revisão arquitetural no IronLog.

---

Realize uma revisão arquitetural do seguinte escopo do IronLog:

**Escopo:** `[MÓDULO | FEATURE | INTEGRAÇÃO]`
**Contexto:** `[DESCREVER a mudança ou área a revisar]`

Ler antes de revisar:
- `.claude/context/architecture.md` — arquitetura atual
- `.claude/context/decisions.md` — decisões tomadas (ADRs)
- `.claude/context/conventions.md` — padrões

Verificar:
1. **Multi-tenant preservation** — Mudança preserva isolamento de gym_id?
2. **Separation of concerns** — Router/Service/Model bem separados?
3. **Acoplamento** — Dependências desnecessárias entre módulos?
4. **API contract** — Breaking changes não documentadas?
5. **Database** — Schema design correto? Índices necessários?
6. **Consistência** — Segue padrões estabelecidos?
7. **Escalabilidade** — Design funciona com 10x mais dados/usuários?

Decisões novas devem gerar ADR em `docs/decisions/`.

Entregar:
- Análise por item
- Issues identificados (BLOCKER / WARNING)
- Recomendações
- ADR se nova decisão tomada
