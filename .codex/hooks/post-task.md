# Hook: Post-Task (Codex)

## Purpose
Checks to perform AFTER completing any coding task in IronLog.

## Verification Commands

Run the appropriate commands for sub-projects touched:

```bash
# API
make lint && make test

# Dashboard
npm run lint && npm run build

# App
flutter analyze && flutter test
```

## Required Outputs

Provide at end of every task:

### 1. Files Changed
List every file created or modified:
```
Created: api/app/models/resource.py
Created: api/alembic/versions/011_add_resource_table.py
Modified: api/app/routers/management.py
```

### 2. Test Results
```
pytest: 47 passed, 0 failed ✅
```

### 3. Lint Results
```
ruff: no issues ✅
```

### 4. Risks Identified
Any new risk discovered during the task should be added to `.claude/context/risks.md`.

### 5. Follow-up Items
Anything that was identified but not done (out of scope):
```
- [ ] Add caching for the new endpoint (performance improvement)
- [ ] Add Playwright test for the new UI component
```

## Quality Gate

Before declaring task complete:
- [ ] Lint passes
- [ ] Tests pass
- [ ] No secrets in any file
- [ ] `gym_id` scope in new queries
- [ ] Migration has `downgrade()`
- [ ] Documentation updated if needed
