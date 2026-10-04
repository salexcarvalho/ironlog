# Prompt: Migration (Codex)

## Usage
Copy this prompt to create a new Alembic migration in IronLog.

---

Create a new Alembic migration for IronLog with the following schema change:

**Change needed:** [DESCRIBE THE SCHEMA CHANGE]
**Reason:** [WHY THIS CHANGE IS NEEDED]
**Impact on existing data:** [DESCRIBE IF ANY ROWS WILL BE AFFECTED]

Follow `.codex/skills/alembic-migration.md`:

1. Check last migration in `api/alembic/versions/` for current state
2. Create new migration file with next sequential number
3. Implement `upgrade()` with the schema change
4. Implement `downgrade()` that fully reverts the change
5. If adding NOT NULL column: include `server_default` or data migration step

Test:
```bash
cd api && make db-migrate       # Apply and verify
cd api && make db-migrate-down  # Rollback and verify
cd api && make db-migrate       # Re-apply to confirm idempotency
cd api && make test             # Confirm tests still pass
```

Deliver:
- Complete migration file (upgrade + downgrade)
- Confirmation: migration applies and rolls back cleanly
- Any data integrity concerns identified
