# Prompt: Bug Fix (Codex)

## Usage
Copy this prompt to investigate and fix a bug in IronLog.

---

Investigate and fix the following bug in IronLog:

**Expected behavior:** [WHAT SHOULD HAPPEN]
**Actual behavior:** [WHAT IS HAPPENING]
**Steps to reproduce:**
1. [Step 1]
2. [Step 2]
3. [Wrong result]

**Sub-project:** [api | dashboard | app]
**Error/Stack trace:**
```
[PASTE ERROR LOG HERE]
```

Follow `.codex/hooks/pre-task.md` before starting.

Investigation process:
1. Reproduce the bug before any code change
2. Identify root cause (not just symptom)
3. Check if the bug affects other flows
4. Implement minimal fix targeting root cause
5. Create regression test that would have caught this bug
6. Verify: bug no longer reproduces, all tests pass

Run security check (`.codex/hooks/security-check.md`) if the fix touches auth or data access.

Deliver:
- Root cause identified
- Files modified (diff)
- Regression test created
- Confirmation: all tests pass and bug no longer reproduces
- If architectural risk found: entry in `.claude/context/risks.md`
