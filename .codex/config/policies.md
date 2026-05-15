# IronLog — Codex Policies

## Core Policies

### 1. Tenant Isolation (CRITICAL)
Every database query on user-owned data MUST include `gym_id` in the WHERE clause.
Violation: immediate rejection — do not generate code that bypasses this.

### 2. No Secret Exposure
Never include real tokens, passwords, API keys, or secret values in any generated file.
Use placeholder comments: `# TODO: load from environment variable`

### 3. No Migration Edits
Never edit files in `api/alembic/versions/`. Always create new migration files.

### 4. Auth Required
All new API endpoints that access user data must include `Depends(get_current_user)`.

### 5. Reversible Changes Only
All generated Alembic migrations must implement both `upgrade()` and `downgrade()`.
A migration with `pass` in `downgrade()` is rejected.

### 6. No Destructive Commands
Never generate or suggest:
- `make db-reset` (drops entire database)
- `rm -rf` on project directories
- `git push --force` on main/develop
- `DROP TABLE` or `DROP COLUMN` without explicit confirmation

### 7. Follow Existing Patterns
Before generating new code, identify the closest existing pattern in the codebase.
New code must be consistent with that pattern (naming, structure, error handling).

### 8. No Global Installs
Never generate commands that install packages globally without explicit user confirmation.

## Policy Violation Handling

If a requested task would violate a policy:
1. State which policy would be violated
2. Explain why
3. Propose an alternative approach that satisfies the intent without the violation
