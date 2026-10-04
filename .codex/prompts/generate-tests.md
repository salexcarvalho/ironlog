# Prompt: Generate Tests (Codex)

## Usage
Copy this prompt to generate tests for IronLog.

---

Generate tests for the following IronLog code:

**File to test:** `[PATH]`
**Framework:** [pytest | playwright | flutter test]
**Scenarios to cover:** [LIST KEY BEHAVIORS]

Follow `.codex/skills/pytest-test.md` (or equivalent for framework).

**Required scenarios for API tests:**
1. Success path with valid data (200/201)
2. Unauthenticated access (401)
3. Insufficient permissions (403)
4. Invalid input (422)
5. Tenant isolation — gym A cannot see gym B data
6. CSRF validation for write endpoints

**Test quality requirements:**
- Each test has a descriptive name
- Tests are isolated (no shared mutable state)
- No real external services (mock Redis, Celery, APIs)
- Fixtures used for test data setup

Run tests after generating:
```bash
cd api && make test         # API
cd dashboard && npm run test:e2e  # Dashboard
cd app && flutter test      # App
```

Deliver:
- Complete test file
- Confirmation that all tests pass
