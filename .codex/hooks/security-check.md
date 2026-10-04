# Hook: Security Check (Codex)

## Purpose
Security verification hook — run on any change touching auth, data access, or configuration.

## Automatic Triggers

Run this hook when changes touch:
- `api/app/routers/**` — new or modified endpoints
- `api/app/models/**` — data model changes
- `api/app/core/**` — core configuration (CRITICAL path)
- `dashboard/src/infra/**` — API client or auth state
- `app/lib/core/**` — Flutter core (auth, routing)

## Checks

### Critical
1. **Tenant leakage**: Does any new query access data without `gym_id` filter?
2. **Auth bypass**: Can any new endpoint be accessed without authentication?
3. **Secret exposure**: Any hardcoded credentials in new/modified files?

### High
4. **Permission escalation**: Can lower-privilege role access higher-privilege endpoint?
5. **Input injection**: Is user input used in raw SQL or shell commands?
6. **CSRF bypass**: Are write endpoints protected?

### Medium
7. **Sensitive data in logs**: Does new logging include PII or tokens?
8. **CORS misconfiguration**: Are CORS origins appropriately restricted?
9. **Rate limit missing**: Do sensitive endpoints (login, register) have rate limits?

## Escalation

- **Critical finding**: Block the task and report immediately
- **High finding**: Report in task output, must be fixed before merge
- **Medium finding**: Add to `.claude/context/risks.md`, plan remediation

## Quick Scan Commands

```bash
# Secrets in staged changes
git diff --cached | grep -iE "(password|secret|token|key)\s*[=:]"

# Missing gym_id in queries
grep -n "select(" api/app/routers/*.py | grep -v "gym_id"
```
