# Hook: Test Check (Codex)

## Purpose
Verify that adequate test coverage exists for any new or modified code.

## Coverage Requirements

| Code Type | Required Tests |
|-----------|----------------|
| New API endpoint | Minimum 5 scenarios (success, 401, 403, 422, tenant isolation) |
| Business logic function | Unit test for each branch |
| Bug fix | Regression test that would have caught the bug |
| New React component | Not required (Playwright covers E2E) |
| New Flutter screen | Widget test for main interactions |

## Validation

```bash
# Run and confirm tests pass BEFORE declaring task done
cd api && make test         # Must be green
cd dashboard && npm run test:e2e   # Must be green
cd app && flutter test      # Must be green
```

## Test Quality Checks

- [ ] Each test has a descriptive name explaining the scenario
- [ ] Tests are isolated (no side effects between tests)
- [ ] No real external services called (mock Redis, Celery, external APIs)
- [ ] Tenant isolation explicitly tested for data access endpoints
- [ ] CSRF tested for all write endpoints

## Missing Tests = Blocker

If a PR contains new data access logic without tenant isolation tests, it is a BLOCKER.
If a PR contains a bug fix without a regression test, it is a WARNING.

## Finding Test Examples

Look at existing test files for patterns:
- `api/tests/test_tenant_isolation.py` — tenant isolation tests
- `api/tests/test_auth_cookie_csrf.py` — auth and CSRF tests
- `dashboard/tests/e2e/` — Playwright E2E patterns
- `app/test/unit/` — Flutter unit test patterns
