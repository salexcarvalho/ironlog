# Prompt: Auditoria de Segurança

Use este prompt para auditoria de segurança no IronLog.

---

Realize uma auditoria de segurança do seguinte escopo do IronLog:

**Escopo:** `[ARQUIVO(S) | MÓDULO | GERAL]`
**Foco:** `[auth | tenant isolation | input validation | geral]`

Siga o skill `.claude/skills/security-audit/SKILL.md` e verificar especificamente:

**Crítico para IronLog:**
- Tenant isolation: toda query tem `gym_id` no WHERE?
- Secrets: algum token, senha ou chave hardcoded?
- Auth: todos os endpoints protegidos têm `Depends(get_current_user)`?
- CSRF: endpoints de escrita validam `X-CSRF-Token`?
- Rate limiting: endpoints sensíveis têm `@limiter.limit()`?

**OWASP Top 10:**
- A01 Broken Access Control
- A02 Cryptographic Failures
- A03 Injection
- A05 Security Misconfiguration
- A07 Identification and Authentication Failures

Entregar relatório no formato:
```
## Security Audit — [Escopo] — [Data]
### Critical / High / Medium / Low
### Passed Checks
### Recommended Actions
```

Riscos novos devem ser registrados em `.claude/context/risks.md`.
