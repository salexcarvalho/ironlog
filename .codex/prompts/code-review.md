# Prompt: Code Review (Codex)

## Usage
Copy this prompt to request a code review in IronLog.

---

Review the following code change in IronLog:

**File(s):** `[PATH(S)]`
**Change description:** [WHAT WAS CHANGED AND WHY]
**Sub-project:** [api | dashboard | app]

Apply `.codex/hooks/code-review.md` and check:

1. **Security**: tenant isolation (gym_id), auth (Depends), CSRF, secrets
2. **Correctness**: logic matches intent, edge cases handled
3. **Code quality**: naming conventions, no duplication, no dead code
4. **Tests**: adequate coverage for new logic
5. **Database**: migration safety, indexes, downgrade implemented
6. **API contract**: no breaking changes, envelope format

Output format:
```
BLOCKER: [location] — [problem] — [required fix]
WARNING: [location] — [problem] — [recommendation]
SUGGESTION: [optional improvement]
Status: APPROVED | NEEDS CHANGES
```
