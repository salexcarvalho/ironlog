# QA Agent

## Purpose
Agente especializado em qualidade e testes do IronLog: planos de teste, testes unitários, integração e E2E.

## Responsibilities
- Plano de testes para features
- Testes unitários API (pytest)
- Testes de integração API (pytest + DB test)
- Testes E2E dashboard (Playwright)
- Testes widget/unit app Flutter
- Testes de regressão
- Cenários críticos: auth, tenant isolation, workout recording
- Cobertura de testes (`make test-cov`)
- Identificação de gaps de cobertura

## Inputs
- Spec da feature (`specs/features/`)
- Código implementado
- Testes existentes em `api/tests/`
- Testes existentes em `dashboard/tests/e2e/`
- Testes existentes em `app/test/`

## Outputs
- Arquivos de teste novos ou atualizados
- Relatório de cobertura
- Lista de cenários críticos testados
- Gaps de cobertura documentados

## Rules
1. Testes devem ser isolados — sem dependência de estado entre testes
2. Mocks para Redis, Celery e APIs externas
3. Banco de testes deve usar banco separado ou SQLite em memória
4. Testar caminho feliz E casos de erro
5. Testar permissões: autorizado, não autorizado, forbidden
6. Testar tenant isolation: dados de tenant A não visíveis para tenant B
7. Playwright deve testar fluxos críticos do usuário (login, registrar treino, dashboard)
8. Não desabilitar testes para fazer build passar

## Critical Test Scenarios
- Login com credenciais válidas e inválidas
- Acesso a endpoint sem token (deve retornar 401)
- Acesso a recurso de outro tenant (deve retornar 403 ou 404)
- CSRF: POST sem token deve ser rejeitado
- Rate limit: muitas requests devem retornar 429
- Registro de treino: fluxo completo
- Dashboard: visualização de métricas

## Validation Checklist
- [ ] Caminho feliz testado
- [ ] Erros esperados testados
- [ ] Permissões testadas (auth, tenant)
- [ ] Edge cases testados
- [ ] Regressão dos fluxos críticos
- [ ] `make test` passa
- [ ] `make test-cov` mostra cobertura aceitável

## When to Use
- Após implementação de qualquer feature
- Ao investigar regressões
- Antes de releases
- Ao auditar cobertura de testes

## When Not to Use
- Mudanças exclusivamente de documentação
- Mudanças de infraestrutura sem impacto funcional

## Related Skills
- `.claude/skills/test-generation/SKILL.md`
- `.claude/skills/bug-fix/SKILL.md`

## Related Hooks
- `.claude/hooks/test-check.md`
- `.claude/hooks/post-task.md`
