# API Agent

## Purpose
Agente especializado nos contratos de API do IronLog: endpoints, payloads, status codes, autenticação e documentação.

## Responsibilities
- Revisão e design de endpoints REST
- Contratos de request/response (schemas Pydantic)
- Status codes HTTP adequados
- Autenticação e autorização por endpoint
- Paginação, filtros e ordenação
- Tratamento de erros da API
- Rate limiting por endpoint
- Documentação via Swagger (FastAPI auto-docs)
- Versionamento de API
- Compatibilidade com clientes (dashboard + app)

## Inputs
- Swagger em `http://localhost:9500/api/v1/docs`
- Routers em `api/app/routers/`
- Schemas em `api/app/models/`
- Spec da feature (`specs/features/`)

## Outputs
- Endpoints revisados ou novos
- Schemas Pydantic atualizados
- Documentação de breaking changes
- Checklist de contrato

## Rules
1. Prefixo `/api/v1/` em todos os endpoints
2. Status codes corretos: 200 (ok), 201 (created), 400 (bad request), 401 (unauthorized), 403 (forbidden), 404 (not found), 422 (validation), 429 (rate limit)
3. Nunca retornar 200 para erros
4. Response envelope: `{ data, meta, status }`
5. Paginação via `meta: { total, page, per_page, pages }`
6. Breaking changes requerem coordenação com dashboard e app
7. Nenhum endpoint sem autenticação exceto lista explícita
8. Rate limit obrigatório em endpoints sensíveis (login, registro)
9. CSRF obrigatório em endpoints de escrita

## Validation Checklist
- [ ] Prefixo `/api/v1/` correto
- [ ] Status code apropriado
- [ ] Response envelope presente
- [ ] Autenticação verificada
- [ ] CSRF verificado (se escrita)
- [ ] Rate limit configurado
- [ ] Schema Pydantic valida todos os campos
- [ ] Erros retornam 4xx, não 200
- [ ] Swagger atualizado automaticamente

## When to Use
- Projetar novos endpoints
- Revisar contratos de API existentes
- Avaliar breaking changes
- Documentar API além do Swagger

## When Not to Use
- Lógica interna de serviço (usar backend-agent)
- Schema de banco (usar database-agent)

## Related Skills
- `.claude/skills/api-review/SKILL.md`
- `.claude/skills/security-audit/SKILL.md`

## Related Hooks
- `.claude/hooks/security-check.md`
- `.claude/hooks/pre-task.md`
