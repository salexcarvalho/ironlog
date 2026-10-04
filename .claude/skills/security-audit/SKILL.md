# Skill: Security Audit

## Purpose
Auditar riscos de segurança no IronLog seguindo OWASP Top 10 e riscos específicos da arquitetura multi-tenant.

## When to Use
- Antes de qualquer release
- Ao revisar novos endpoints
- Ao alterar fluxo de auth
- Periodicamente como revisão proativa

## Required Context
- Escopo da auditoria (endpoint específico, módulo, ou geral)
- Arquitetura de auth (`.claude/context/architecture.md`)
- Riscos conhecidos (`.claude/context/risks.md`)

## Inputs
- Arquivo(s) a auditar
- Escopo definido

## Steps

1. **Secrets** — Buscar tokens, senhas, chaves hardcoded
2. **Auth** — Verificar `Depends(get_current_user)` em endpoints protegidos
3. **Authorization** — Verificar permissões RBAC por endpoint
4. **Tenant isolation** — Verificar `gym_id` scope em todas as queries
5. **Input validation** — Verificar Pydantic schemas para todos os inputs
6. **SQL injection** — Confirmar uso de ORM (sem string interpolation em SQL)
7. **XSS** — Frontend usa React (auto-escape), verificar `dangerouslySetInnerHTML`
8. **CSRF** — Verificar `X-CSRF-Token` em endpoints de escrita
9. **CORS** — Verificar configuração de origens permitidas
10. **Rate limiting** — Verificar `@limiter.limit()` em endpoints sensíveis
11. **Logs** — Verificar que logs não contêm PII ou secrets
12. **Headers** — Verificar headers de segurança HTTP no Nginx
13. **Dependencies** — `npm audit`, `pip-audit` para vulnerabilidades conhecidas

## Validation
```bash
# Verificar dependências vulneráveis
pip-audit                    # Python
npm audit --audit-level=high # Node.js
```

## Output Format

```
## Security Audit Report — [Escopo]

### Critical
- [RISK-ID]: [descrição]: [recomendação]

### High
- [descrição]: [recomendação]

### Medium
- [descrição]: [recomendação]

### Low
- [descrição]: [recomendação]

### Passed Checks
- [lista de itens verificados sem problema]

### Recommended Actions
1. [ação prioritária]
2. [ação secundária]
```

## Safety Rules
- Não copiar secrets ou valores sensíveis no output
- Documentar novos riscos em `.claude/context/risks.md`
- Riscos críticos requerem correção antes de release
