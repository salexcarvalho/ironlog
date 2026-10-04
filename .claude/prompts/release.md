# Prompt: Release

Use este prompt para preparar e validar um release do IronLog.

---

Prepare o release `[VERSÃO]` do IronLog para o ambiente `[staging | produção]`.

**Branch:** `[BRANCH]`
**Mudanças incluídas:**
```
[LISTA DE COMMITS OU DESCRIÇÃO DAS MUDANÇAS]
```

**Sub-projetos afetados:** `[api | dashboard | app]`
**Migrations pendentes:** `[sim/não — se sim, listar]`

Execute o skill `.claude/skills/deployment-review/SKILL.md` completo:

1. Verificar testes (`make test`, `npm run test:e2e`, `flutter test`)
2. Verificar lint e build
3. Verificar migrations (upgrade + downgrade testados)
4. Verificar variáveis de ambiente
5. Verificar sem secrets hardcoded
6. Preparar rollback plan

Entregar:
- Checklist completo (itens verificados/pendentes)
- Riscos identificados
- Rollback plan documentado
- Decision: APPROVED / BLOCKED (com motivo se bloqueado)
