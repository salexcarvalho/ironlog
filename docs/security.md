# Segurança — IronLog

## Modelo de Ameaças

O IronLog é um SaaS multi-tenant B2B2C. Os principais riscos são:

1. **Vazamento entre tenants** (CRÍTICO) — dados de uma academia visíveis para outra
2. **Escalada de privilégios** — usuário acessando dados além da sua permissão
3. **Secrets expostos** — chaves JWT ou senhas hardcoded no código

Ver `.ai/risks.md` para lista completa de riscos.

## Autenticação

- JWT em HTTP-only cookies (não acessíveis via JavaScript)
- Cookies: `ironlog_access_token`, `ironlog_refresh_token`
- CSRF token em cookie separado: `ironlog_csrf_token`
- Header obrigatório em requests de escrita: `X-CSRF-Token`

## Autorização (RBAC)

Papéis por ordem de permissão:
- `superadmin` — acesso total (apenas sistema)
- `admin` — gerenciar academia
- `manager` — gerenciar membros e treinos
- `trainer` — criar treinos e acompanhar alunos
- `member` — ver próprios dados
- `guest` — acesso limitado

Implementado via `Depends()` no FastAPI.

## Isolamento Multi-Tenant

**Regra crítica:** Todo acesso a dado do usuário **DEVE** incluir `gym_id` no WHERE.

```python
# ✅ Correto
statement = select(User).where(User.gym_id == gym_id, User.id == user_id)

# ❌ ERRADO — busca dados de todos os tenants
statement = select(User).where(User.id == user_id)
```

Ver `api/app/core/tenant.py` para utilitários de tenant scope.

## Proteção contra Injeção

- SQLModel/SQLAlchemy: queries parametrizadas automáticas
- Pydantic: validação de todos os inputs de API
- Nunca construir SQL por concatenação de strings

## Headers de Segurança (Nginx)

Configurado em `api/scripts/nginx.conf`:
- `X-Frame-Options: DENY`
- `X-Content-Type-Options: nosniff`
- `Strict-Transport-Security`
- `Content-Security-Policy`

## Secrets

- Nunca commitar `.env` com valores reais
- `SECRET_KEY` e `JWT_SECRET_KEY` nunca devem ser placeholders em produção
- Usar gerador de chaves seguras: `python -c "import secrets; print(secrets.token_hex(32))"`

## Rate Limiting

Implementado com `slowapi`. Endpoints sensíveis têm limites:
- Login: limite mais restritivo para prevenir brute force
- API geral: limite por IP e por usuário autenticado

## Dependências

```bash
# Verificar vulnerabilidades regularmente
pip-audit                     # Python
npm audit --audit-level=high  # Node.js
```

## Checklist de Segurança para Novos Endpoints

- [ ] `Depends(get_current_user)` presente
- [ ] Permissão RBAC correta verificada
- [ ] `gym_id` no WHERE de todas as queries
- [ ] `X-CSRF-Token` validado (endpoints de escrita)
- [ ] Rate limiting configurado
- [ ] Input validado com Pydantic
- [ ] Mensagens de erro não expõem internals
- [ ] Logs não contêm PII ou secrets

Ver skill `.claude/skills/security-audit/SKILL.md` para auditoria completa.
