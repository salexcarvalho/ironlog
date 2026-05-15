# Prompt: New Feature (Codex)

## Usage
Copy this prompt to implement a new feature in IronLog.

---

Implement the feature described in the spec below for IronLog.

**Spec file:** `specs/features/[FEATURE-NAME].spec.md`
**Target sub-project(s):** [api | dashboard | app | cross-cutting]

Before implementing:
1. Read the spec completely and confirm understanding of acceptance criteria
2. Identify the closest existing pattern in the codebase to follow
3. List all files to create or modify

Implementation order:
1. Migration (if schema changes needed) — follow `.codex/skills/alembic-migration.md`
2. SQLModel model — follow `.codex/skills/sqlmodel-model.md`
3. API endpoint — follow `.codex/skills/api-endpoint.md`
4. React component or Flutter screen (if frontend needed)
5. Tests — follow `.codex/skills/pytest-test.md`
6. Run security check — follow `.codex/hooks/security-check.md`

Requirements:
- Every query must include `gym_id` scope
- All protected endpoints need `Depends(get_current_user)`
- All responses follow envelope format `{ data, meta, status }`
- Tests must cover tenant isolation

Deliver:
- List of files created/modified
- Test results (all passing)
- Any risks identified
