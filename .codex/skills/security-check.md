# Skill: Security Check (Codex)

## Purpose
Verify security posture of new or modified IronLog code.

## Quick Checklist

Run before every commit touching auth, routes, or data access:

### Tenant Isolation
```bash
# Search for queries missing gym_id
grep -rn "select(User)\|select(Workout)\|select(Session)" api/app/routers/ \
  | grep -v "gym_id"
```

### Hardcoded Secrets
```bash
# Search for potential secrets
grep -rn "SECRET\|PASSWORD\|TOKEN\|KEY\s*=" api/app/ \
  | grep -v ".env\|settings\|test\|example"
```

### Missing Auth
```bash
# Find routes without Depends(get_current_user)
grep -n "@router\." api/app/routers/*.py -A 5 \
  | grep -v "get_current_user\|health\|login\|register"
```

## OWASP Top 10 Quick Map for IronLog

| Risk | IronLog Mitigation |
|------|--------------------|
| A01 Broken Access Control | gym_id scope + RBAC Depends() |
| A02 Cryptographic Failures | JWT HS256, bcrypt passwords, HTTPS |
| A03 Injection | SQLModel ORM (parameterized queries) |
| A04 Insecure Design | Multi-tenant by design, spec-first |
| A05 Misconfiguration | DEBUG=false, CORS configured, no default secrets |
| A07 Auth Failures | HTTP-only cookies, CSRF token, refresh rotation |
| A09 Logging Failures | Never log passwords or tokens |

## Output Format
- CRITICAL: [must fix before any deploy]
- HIGH: [fix in current sprint]
- MEDIUM: [track in .claude/context/risks.md]
