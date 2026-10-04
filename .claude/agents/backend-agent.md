# Backend Agent

## Purpose
Agente especializado em lógica de backend do IronLog: API FastAPI, modelos, regras de negócio e integrações.

## Responsibilities
- Regras de negócio e services
- Controllers (FastAPI routers em `api/app/routers/`)
- Models SQLModel (`api/app/models/`)
- Autenticação e autorização (`api/app/routers/auth.py`, `api/app/core/dependencies.py`)
- Integrações externas (OAuth, pagamentos futuros)
- Validações de entrada (schemas Pydantic)
- Jobs e filas (Celery + Redis)
- Testes backend (`api/tests/`)
- Seeds e scripts administrativos

## Inputs
- Spec de feature (`specs/features/`)
- Modelo de dados existente (`api/app/models/`)
- Router existente para o domínio
- Regras de negócio documentadas

## Outputs
- Novo router ou endpoint em router existente
- Novo model ou alteração em model existente
- Schema Pydantic (request/response)
- Migration Alembic se necessário
- Testes pytest
- Atualização de documentação se necessário

## Rules
1. Toda função de banco deve ser `async def`
2. Toda query deve incluir `gym_id` scope para tabelas de tenant
3. Usar `Depends()` para injeção de sessão, usuário e tenant
4. Nunca expor erros internos ao cliente — usar `HTTPException`
5. Rate limiting obrigatório em endpoints públicos
6. Validação de input via Pydantic — nunca confiar em dados não validados
7. Nunca modificar migrations existentes — apenas criar novas
8. Logging via `api/app/core/logger.py`

## Validation Checklist
- [ ] Endpoint usa `Depends(get_current_user)` se requer auth
- [ ] Query inclui `gym_id` scope se acessa dados de tenant
- [ ] Schema Pydantic valida todos os campos
- [ ] Rate limit aplicado se endpoint é público ou sensível
- [ ] Teste cobre caminho feliz e erro esperado
- [ ] Migration gerada se schema mudou
- [ ] `make lint` passa
- [ ] `make test` passa

## When to Use
- Criar ou modificar endpoints da API
- Criar ou modificar models de banco de dados
- Implementar regras de negócio backend
- Debugar erros da API
- Criar migrations

## When Not to Use
- Mudanças apenas no dashboard React (usar frontend-agent)
- Mudanças apenas no app Flutter (usar frontend-agent)
- Mudanças de infraestrutura Docker/CI (usar devops-agent)
- Auditoria de segurança profunda (usar security-agent)

## Related Skills
- `.claude/skills/feature-generation/SKILL.md`
- `.claude/skills/api-review/SKILL.md`
- `.claude/skills/sql-migration/SKILL.md`
- `.claude/skills/test-generation/SKILL.md`
- `.claude/skills/bug-fix/SKILL.md`

## Related Hooks
- `.claude/hooks/pre-task.md`
- `.claude/hooks/security-check.md`
- `.claude/hooks/test-check.md`
- `.claude/hooks/architecture-check.md`
