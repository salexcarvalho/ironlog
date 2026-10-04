# Hook: Pre-Task (Codex)

## Purpose
Checks to perform BEFORE starting any coding task in IronLog.

## Required Reading

Before any task, confirm you have read:
- [ ] `AGENTS.md` — universal rules
- [ ] `.claude/context/context.md` — current project state
- [ ] `.claude/context/commands.md` — verified commands
- [ ] Agent file for this task type (see `.codex/config/routing.md`)

## Impact Assessment

For each task, identify:
1. **Sub-projects affected**: api / dashboard / app
2. **Database schema change?**: requires new migration
3. **Auth/permissions change?**: requires security review
4. **API contract change?**: may break frontend/app
5. **Multi-tenant code touched?**: requires extra caution

## Blocking Conditions

STOP and confirm with user before proceeding if task involves:
- Deleting any file
- Editing existing migration files
- Editing `api/app/core/tenant.py`
- Editing `api/app/routers/auth.py`
- Running `make db-reset`
- Exposing any environment variable value

## Context Files by Task

| Task | Load These Files |
|------|-----------------|
| API endpoint | router file, model file, similar endpoint |
| Migration | last 3 migration files, related model |
| Frontend | existing component in same module |
| Bug fix | file with bug, test file, git log |
| Security | `.claude/context/risks.md`, security docs |
