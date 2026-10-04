# Prompt: Security Audit (Codex)

## Usage
Copy this prompt to perform a security audit in IronLog.

---

Perform a security audit on the following scope of IronLog:

**Scope:** [FILE(S) | MODULE | ENDPOINT | GENERAL]
**Focus area:** [auth | tenant isolation | input validation | general]
**Sub-project:** [api | dashboard | app]

Apply `.codex/skills/security-check.md` and check:

**Critical for IronLog:**
- Tenant isolation: every query filters by `gym_id`?
- Secrets: any token, password, or key hardcoded?
- Auth: every protected endpoint has `Depends(get_current_user)`?
- CSRF: write endpoints validate `X-CSRF-Token`?
- Rate limiting: sensitive endpoints have `@limiter.limit()`?

**OWASP Top 10 relevant items:**
- A01 Broken Access Control (multi-tenant, RBAC)
- A02 Cryptographic Failures (JWT, passwords)
- A03 Injection (SQL, command injection)
- A05 Security Misconfiguration (CORS, DEBUG, defaults)
- A07 Authentication Failures (cookie handling, session)

Output:
```
## Security Audit — [Scope] — [Date]
### Critical: [items]
### High: [items]
### Medium: [items]
### Passed Checks: [items]
### Recommended Actions: [prioritized list]
```

New risks must be added to `.claude/context/risks.md`.
