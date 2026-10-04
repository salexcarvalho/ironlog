# Validation

## Required Checks

Antes de finalizar qualquer tarefa:

- [ ] **Build passa** — `npm run build` (dashboard) / `flutter build apk` (app) / API sobe sem erros
- [ ] **Lint passa** — `make lint` (API) / `npm run lint` (dashboard) / `flutter analyze` (app)
- [ ] **Testes passam** — `make test` (API) / `npm run test:e2e` (dashboard) / `flutter test` (app)
- [ ] **Nenhum secret exposto** — checar diff por tokens, senhas, chaves
- [ ] **Tenant isolation preservada** — novas queries incluem `gym_id` scope
- [ ] **Migrations têm rollback** — `alembic downgrade` testado

## Optional Checks

- [ ] Cobertura de testes melhorou ou manteve (`make test-cov`)
- [ ] Performance não degradou em queries críticas
- [ ] Documentação atualizada
- [ ] ADR criado para decisões técnicas relevantes

## Manual Checks

- [ ] Fluxo principal testado manualmente (login, registro de treino, dashboard)
- [ ] Responsividade do dashboard verificada
- [ ] Comportamento offline do app verificado (quando aplicável)
- [ ] White-label não quebrado (branding customizado por tenant)

## Automated Checks

| Check | Command | Scope |
|-------|---------|-------|
| Lint API | `make lint` | `api/app/` |
| Format API | `make format` | `api/app/` |
| Tests API | `make test` | `api/tests/` |
| Lint Dashboard | `npm run lint` | `dashboard/src/` |
| Build Dashboard | `npm run build` | `dashboard/` |
| E2E Dashboard | `npm run test:e2e` | `dashboard/tests/e2e/` |
| Analyze Flutter | `flutter analyze` | `app/lib/` |
| Tests Flutter | `flutter test` | `app/test/` |

## Quality Gate

Para PR ser considerado pronto:

1. Todos os **Required Checks** passando
2. Nenhum risco crítico introduzido (ver `.claude/context/risks.md`)
3. Nenhuma migration existente modificada
4. Código revisado por ao menos um agente de revisão
5. Spec existente (em `specs/features/`) se for nova feature

## Final Checklist

```
[ ] Código analisado e entendido
[ ] Impacto em API, DB, frontend e deploy avaliado
[ ] Testes escritos ou justificativa documentada
[ ] Segurança revisada (auth, inputs, permissões)
[ ] Documentação atualizada se necessário
[ ] Nenhum secret exposto
[ ] Nenhum arquivo crítico deletado
[ ] Nenhuma migration existente modificada
[ ] Isolamento multi-tenant preservado
[ ] Resultado documentado em results/ se significativo
```
