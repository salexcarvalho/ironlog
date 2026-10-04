# Security Policy

## Reporting a vulnerability

Please **do not** open a public issue for security problems.
Use GitHub's private vulnerability reporting ("Security" tab → "Report a vulnerability")
and include steps to reproduce, affected component (api / app / dashboard) and impact.

We aim to acknowledge reports within 3 business days.

## Secrets

- Never commit `.env`, `app/env/*.json`, keystores or API tokens (only `*.example` templates).
- Production refuses to start with insecure defaults (see `api/app/core/config.py`).
- If a secret is committed by mistake, rotate it immediately — removing it from git history is not enough.
