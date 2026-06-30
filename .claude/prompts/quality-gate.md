# Prompt: Quality Gate Final

Use este prompt antes de qualquer merge ou release.

---

Execute o quality gate final para o seguinte PR/branch do IronLog:

**Branch/PR:** `[NOME]`
**Sub-projetos afetados:** `[api | dashboard | app]`
**Tipo:** `[feature | bugfix | refactor | hotfix | release]`

Siga o skill `.claude/skills/final-quality-gate/SKILL.md` e verificar TODOS os itens:

**Obrigatório antes de aprovar:**
```bash
make lint && make test           # API
npm run lint && npm run build    # Dashboard
flutter analyze && flutter test  # App
```

Checklist completo:
- Code Quality (lint, padrões, sem TODO críticos)
- Tests (passando, novos cenários criados)
- Security (secrets, auth, tenant scope, CSRF)
- Database (migrations com downgrade, sem edições)
- API Contract (envelope, status codes, sem breaking changes)
- Documentation (atualizada se necessário)
- Build (Docker, npm build sem warnings críticos)

Entregar tabela de status por categoria e decision final:
- ✅ APPROVED — pronto para merge
- ❌ BLOCKED — lista de blockers que precisam ser resolvidos
