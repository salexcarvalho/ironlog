# Skill: API Review

## Purpose
Revisar endpoints da API do IronLog: contratos, segurança, consistência e boas práticas REST.

## When to Use
- Ao criar novos endpoints
- Ao revisar PRs com mudanças de API
- Ao auditar API existente antes de release
- Ao documentar breaking changes

## Required Context
- Swagger em `http://localhost:9500/api/v1/docs`
- Router file do domínio
- Schemas Pydantic correspondentes

## Inputs
- Router file(s) a revisar
- Schemas Pydantic
- Contexto de negócio

## Steps

1. **Rotas** — Prefixo correto? Método HTTP adequado? Nome descritivo?
2. **Auth** — `Depends(get_current_user)` presente? Permissão RBAC correta?
3. **Tenant scope** — Query inclui `gym_id`?
4. **Input validation** — Schema Pydantic valida todos os campos?
5. **Status codes** — 200/201/400/401/403/404/422/429 usados corretamente?
6. **Response** — Envelope `{ data, meta, status }` presente?
7. **Paginação** — Endpoints de lista têm `page` e `per_page`?
8. **Rate limit** — `@limiter.limit()` configurado?
9. **CSRF** — Validado em endpoints de escrita?
10. **Erros** — Mensagens de erro não expõem internals?
11. **Documentação** — FastAPI docstring/tags preenchidos?

## Validation
```bash
# Iniciar API e verificar Swagger
make dev
# Acessar http://localhost:9500/api/v1/docs

# Testes
make test
```

## Output Format

```
## API Review — [Router/Endpoint]

### Contract Issues
- [endpoint]: [problema]: [correção]

### Security Issues
- [endpoint]: [problema]: [correção]

### Consistency Issues
- [problema]: [correção]

### Breaking Changes
- [mudança que quebra clientes existentes]

### Status: APPROVED / NEEDS CHANGES
```

## Safety Rules
- Breaking changes requerem coordenação com dashboard e app
- Não remover campos de response sem deprecation period
- Rate limits muito restritivos podem quebrar clientes legítimos
