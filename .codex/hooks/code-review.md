# Hook: Code Review (Codex)

## Purpose
Checklist for reviewing any code change in IronLog.

## Review Order

### 1. Security (highest priority)
- [ ] No secrets hardcoded
- [ ] All new endpoints have `Depends(get_current_user)`
- [ ] All queries filter by `gym_id`
- [ ] Write endpoints validate CSRF
- [ ] Input validated with Pydantic/Zod

### 2. Correctness
- [ ] Logic matches the spec/requirement
- [ ] Edge cases handled (empty lists, null values, max limits)
- [ ] Error cases return appropriate HTTP status codes
- [ ] Async functions properly awaited

### 3. Code Quality
- [ ] Follows naming conventions (`.claude/context/conventions.md`)
- [ ] No duplicate code (check for existing utilities)
- [ ] No complex functions (suggest split if > 50 lines)
- [ ] No dead code or debug prints

### 4. Tests
- [ ] New logic has corresponding tests
- [ ] Tests cover success and error paths
- [ ] Tenant isolation tested (gym A ≠ gym B)

### 5. Database (if applicable)
- [ ] Migration has both `upgrade()` and `downgrade()`
- [ ] No edits to existing migration files
- [ ] New columns with `NOT NULL` have `server_default`
- [ ] Index on new foreign keys

### 6. API Contract (if applicable)
- [ ] Response follows envelope format
- [ ] No breaking changes without documentation
- [ ] Pagination for list endpoints

## Output Format

```
BLOCKER: [file:line] — [problem] — [fix required]
WARNING: [file:line] — [problem] — [recommendation]
SUGGESTION: [optional improvement]
Status: APPROVED | NEEDS CHANGES
```
