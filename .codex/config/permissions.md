# IronLog — Codex Permissions

## Allowed Operations

### File Operations
- ✅ Read any file in the workspace
- ✅ Create new files in any directory
- ✅ Edit existing source files
- ✅ Create new Alembic migration files in `api/alembic/versions/`

### Terminal Commands
- ✅ `make test` — run API tests
- ✅ `make lint` — run API linter
- ✅ `make format` — format API code
- ✅ `make db-migrate` — apply pending migrations
- ✅ `make db-migrate-down` — roll back one migration
- ✅ `make dev` / `make run` — start API server
- ✅ `make infra` — start infrastructure containers
- ✅ `npm run dev` — start dashboard
- ✅ `npm run build` — build dashboard
- ✅ `npm run lint` — lint dashboard
- ✅ `npm run test:e2e` — run Playwright tests
- ✅ `flutter run` / `flutter test` / `flutter build apk` — Flutter commands
- ✅ `pip install` / `npm install` / `flutter pub get` — install dependencies
- ✅ `git status` / `git log` / `git diff` — read-only git operations

## Restricted Operations (Require Explicit Confirmation)

- ⚠️ `make db-reset` — drops entire database
- ⚠️ `git push` / `git push --force` — pushing to remote
- ⚠️ `git commit` — committing changes
- ⚠️ Deleting files
- ⚠️ Editing `.env` files
- ⚠️ Editing existing migration files in `api/alembic/versions/`
- ⚠️ Editing `api/app/core/tenant.py`
- ⚠️ Editing `api/app/routers/auth.py`
- ⚠️ Editing `docker-compose.yml` (production)

## Denied Operations

- ❌ Reading `.env` file content (may contain secrets)
- ❌ Committing secrets or credentials
- ❌ `rm -rf` on project directories
- ❌ Global package installs without confirmation
- ❌ Modifying CI/CD configuration without review
