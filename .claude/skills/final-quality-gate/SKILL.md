# Skill: Final Quality Gate

## Purpose
Checklist final de qualidade antes de merge ou release do IronLog. Agrega todas as verificações em uma avaliação go/no-go.

## When to Use
- Antes de merge de feature branch para develop
- Antes de qualquer release candidate
- Como revisão final após sprint

## Required Context
- Lista de mudanças no PR/release
- Sub-projetos afetados

## Inputs
- Branch ou PR a avaliar
- Sub-projetos afetados (api/dashboard/app)

## Checklist

### Code Quality
- [ ] Lint sem erros (ruff / ESLint / flutter analyze)
- [ ] Sem TODO/FIXME críticos adicionados sem issue
- [ ] Código segue convenções (`.claude/context/conventions.md`)
- [ ] Sem código comentado desnecessário
- [ ] Sem imports não utilizados

### Tests
- [ ] `make test` passa (API)
- [ ] `npm run test:e2e` passa (Dashboard)
- [ ] `flutter test` passa (App)
- [ ] Novos cenários de teste criados para novas features
- [ ] Nenhum teste marcado como skip sem justificativa

### Security
- [ ] Sem secrets hardcoded
- [ ] Auth verificada em novos endpoints
- [ ] Tenant scope verificado em novas queries
- [ ] CSRF verificado em novos endpoints de escrita
- [ ] Input validation com Pydantic/Zod

### Database
- [ ] Migrations têm `downgrade()` implementado
- [ ] Não há migrations editadas (apenas novas)
- [ ] Novos índices criados para campos de busca

### API Contract
- [ ] Resposta segue envelope `{ data, meta, status }`
- [ ] Status codes corretos
- [ ] Sem breaking changes não documentadas

### Documentation
- [ ] AGENTS.md / `.claude/context/context.md` atualizado se necessário
- [ ] Novos riscos registrados em `.claude/context/risks.md`
- [ ] ADR criado para decisões arquiteturais

### Build
- [ ] `docker build` sem erros
- [ ] `npm run build` sem warnings críticos

## Output Format

```
## Final Quality Gate — [PR/Branch] — [Data]

### Status por Categoria
| Categoria      | Status  | Observações |
|----------------|---------|-------------|
| Code Quality   | ✅/❌   |             |
| Tests          | ✅/❌   |             |
| Security       | ✅/❌   |             |
| Database       | ✅/❌   |             |
| API Contract   | ✅/❌   |             |
| Documentation  | ✅/❌   |             |
| Build          | ✅/❌   |             |

### Issues Críticos (Blockers)
- [item]: [problema]: [ação necessária]

### Warnings (Non-blockers)
- [item]: [problema]: [recomendação]

### Decision: ✅ APPROVED / ❌ BLOCKED
```

## Safety Rules
- Um único BLOCKER impede o merge
- Warnings devem ser registrados como issues para próximo sprint
- Quality gate não pode ser pulado — documentar exceções explicitamente
