# Workflow: Criar Novo Endpoint de API

Agentes de referência: [`../agents/backend-agent.md`](../agents/backend-agent.md), [`../agents/api-agent.md`](../agents/api-agent.md).

1. Verificar se o domínio já tem router em `api/app/routers/` — adicionar lá, não criar router solto.
2. Schema Pydantic de request/response (`{Entity}Create`, `{Entity}Update`, `{Entity}Response`).
3. Prefixo `/api/v1/`, status codes corretos, response envelope `{ data, meta, status }`.
4. `Depends(get_current_user)` se exigir auth; declarar explicitamente se for rota pública.
5. Toda query de dado de tenant inclui `gym_id` scope — **inegociável** (ver [`../rules.md`](../rules.md)).
6. CSRF obrigatório se for endpoint de escrita; rate limit se for sensível (login, registro).
7. Migration Alembic nova se schema mudou (nunca editar existente — ver [`../agents/database-agent.md`](../agents/database-agent.md)).
8. Testes pytest cobrindo caminho feliz + erro esperado + permissão.
9. Validar: `make lint`, `make test`. Swagger atualiza automaticamente.

Checklist completo: [`../agents/api-agent.md`](../agents/api-agent.md#validation-checklist).
