# Workflow: Release

Checklist completo: [`../agents/release-agent.md`](../agents/release-agent.md). Resumo:

1. Todos os testes passando (`make test`, `npm run test:e2e`, `flutter test`).
2. Lint sem erros nos três sub-projetos.
3. Nenhuma migration existente modificada; migrations novas testadas com `downgrade`.
4. Backup do banco agendado (`make db-backup`).
5. `.env` de produção verificado (sem placeholders) — nunca pelo Claude diretamente, apenas checklist.
6. CORS restrito, rate limits adequados.
7. Deploy: migrations antes do app, depois health check.
8. Pós-deploy: testar fluxo crítico (login, registro de treino), checar dashboard e Swagger.
9. Documentar rollback plan antes de iniciar.
10. Registrar resultado em [`../../results/`](../../results/).

Prompt pronto: [`../prompts/release.md`](../prompts/release.md).

## Checklist manual — Branch Protection no GitHub (ação humana, não automatizável pelo Claude)

Pendência identificada em 2026-06-30 (ver `STATUS.md`/`GAP_ANALYSIS.md` seção 3.1): `origin/main` está dessincronizado de `develop` e não há branch protection configurada. Configurar manualmente em **GitHub → Settings → Branches**, seguindo `WORKFLOW.md`:

### `main`
- [ ] Exigir 2 aprovações de PR
- [ ] Dismiss stale reviews ao push de novo commit
- [ ] Exigir branches atualizadas antes de merge (up to date with base)
- [ ] Exigir status checks verdes (`ci-api`, `ci-app`, `ci-dashboard`)
- [ ] Bloquear force-push
- [ ] Bloquear deleção da branch

### `develop`
- [ ] Exigir 1 aprovação de PR
- [ ] Exigir status checks verdes
- [ ] Permitir squash/rebase merge

### Antes de configurar
- [ ] Abrir e mergear uma PR `develop` → `main` para sincronizar (origin/main está parado em 2026-04-29, develop tem commits até 2026-05-15+)
- [ ] Validar que os 3 workflows de CI (`ci-api.yml`, `ci-app.yml`, `ci-dashboard.yml`) rodam verde nessa PR de teste antes de ativar a exigência de status checks (senão nenhuma PR consegue mergear)
