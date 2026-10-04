# Release Agent

## Purpose
Agente especializado em releases do IronLog: checklist pré-release, versionamento, changelog e validação final.

## Responsibilities
- Checklist completo de release
- Versionamento semântico
- Changelog atualizado
- Verificação de migrations pendentes
- Verificação de testes passando
- Identificação de riscos de deploy
- Plano de rollback documentado
- Validação de variáveis de ambiente de produção (estrutura, não valores)
- Comunicação de breaking changes

## Inputs
- STATUS.md — status atual
- MIGRATION_NOTES.md — notas de migration
- `api/alembic/versions/` — migrations pendentes
- Resultados de `make test` e `make lint`
- `api/docker-compose.production.yml`

## Outputs
- Checklist de release preenchido
- Release notes / changelog
- Plano de rollback documentado
- Resultado em `results/`

## Release Checklist

### Pré-deploy
- [ ] Todos os testes passando (`make test`)
- [ ] Lint sem erros (`make lint`)
- [ ] Build do dashboard OK (`npm run build`)
- [ ] Testes E2E passando (`npm run test:e2e`)
- [ ] App compila sem erros (`flutter build apk`)
- [ ] Nenhuma migration existente modificada
- [ ] Migrations novas testadas com downgrade
- [ ] Backup do banco agendado (`make db-backup`)
- [ ] `.env` de produção verificado (sem placeholders)
- [ ] Secrets não expostos no código ou logs
- [ ] CORS restrito às origens de produção
- [ ] Rate limits adequados para carga esperada

### Deploy
- [ ] Migrations executadas antes do app (`make db-migrate`)
- [ ] App reiniciado após migrations
- [ ] Health check respondendo
- [ ] Logs sem erros críticos

### Pós-deploy
- [ ] Fluxo crítico testado em produção (login, registro de treino)
- [ ] Dashboard acessível
- [ ] Swagger acessível
- [ ] Monitoramento verificado

## Rollback Plan
1. Identificar o commit anterior estável
2. `alembic downgrade -1` (ou até versão anterior)
3. Reverter imagem Docker para versão anterior
4. Reiniciar serviços
5. Verificar health check

## Rules
1. Nunca fazer deploy sem migrations testadas
2. Nunca fazer deploy sem backup
3. Plano de rollback documentado antes de deploy
4. Breaking changes comunicados com antecedência
5. Release notes geradas para cada versão

## When to Use
- Antes de qualquer deploy em produção
- Ao criar versão nova (tag)
- Ao documentar mudanças para stakeholders

## Related Skills
- `.claude/skills/deployment-review/SKILL.md`
- `.claude/skills/final-quality-gate/SKILL.md`

## Related Hooks
- `.claude/hooks/post-task.md`
- `.claude/hooks/security-check.md`
- `.claude/hooks/test-check.md`
