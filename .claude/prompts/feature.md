# Prompt: Nova Feature

Use este prompt para implementar uma nova feature no IronLog.

---

Implemente a feature descrita na spec abaixo para o projeto IronLog:

**Spec:** `specs/features/[NOME].spec.md`
**Sub-projeto(s):** `[api | dashboard | app | cross-cutting]`
**Branch:** `[feature/nome-da-feature]`

Antes de implementar:
1. Ler a spec completa e confirmar entendimento dos critérios de aceite
2. Identificar padrão similar já implementado no projeto
3. Listar arquivos a criar/modificar

Implementar seguindo `.claude/skills/feature-generation/SKILL.md`:
- Tenant scope obrigatório em toda query nova (`gym_id`)
- Auth com `Depends(get_current_user)` em endpoints protegidos
- Migrations novas, nunca editar existentes
- Testes para caminhos feliz e de erro

Ao final, executar `.claude/skills/final-quality-gate/SKILL.md` e entregar:
- Lista de arquivos criados/modificados
- Confirmação de testes passando
- Riscos identificados
