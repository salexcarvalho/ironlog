# IronLog — Codex Model Configuration

## Default Model

```json
{
  "model": "o4-mini",
  "fallback": "gpt-4o"
}
```

## Model Selection by Task

| Task Type | Recommended Model | Reason |
|-----------|------------------|--------|
| Code generation (complex) | `o4-mini` | Reasoning for complex logic |
| Code generation (simple) | `gpt-4o` | Fast, cost-effective |
| Code review | `o4-mini` | Thorough analysis |
| Test generation | `gpt-4o` | Pattern-based, fast |
| Documentation | `gpt-4o` | Language quality |
| Security audit | `o4-mini` | Deep reasoning required |
| SQL migration | `o4-mini` | High-stakes, needs precision |
| Bug investigation | `o4-mini` | Root cause analysis |

## Context Window

- Prefer reading only relevant files (not entire project)
- Use `.claude/context/context.md` as primary context injection
- Limit file reads to files directly related to the task

## Notes

- Never use experimental/preview models in production workflows without explicit approval
- For complex multi-file refactors, prefer chunking over single large requests
