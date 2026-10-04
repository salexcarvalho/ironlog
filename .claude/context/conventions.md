# Conventions

## Naming

### Python (API)
- Files: `snake_case.py`
- Classes: `PascalCase`
- Functions/variables: `snake_case`
- Constants: `UPPER_SNAKE_CASE`
- Pydantic models: `{Entity}Create`, `{Entity}Update`, `{Entity}Response`, `{Entity}Public`
- Router files: one per domain, named after domain (e.g., `users.py`, `workouts.py`)
- Model files: one per domain in `api/app/models/`

### TypeScript (Dashboard)
- Files: `PascalCase.tsx` for components, `camelCase.ts` for utilities
- Components: `PascalCase`
- Hooks: `useCamelCase`
- Types/Interfaces: `PascalCase`
- Constants: `UPPER_SNAKE_CASE`
- Modules: kebab-case directory names (e.g., `data-quality/`, `social-ops/`)

### Dart (Mobile)
- Files: `snake_case.dart`
- Classes: `PascalCase`
- Variables/functions: `camelCase`
- Constants: `kCamelCase` (Flutter convention)
- Providers: `camelCaseProvider`
- Notifiers: `PascalCaseNotifier`

## Folder Organization

### API
- One router file per domain in `routers/`
- One model file per domain in `models/`
- Core infrastructure only in `core/`
- No business logic in routers — delegate to services or inline (simple cases)

### Dashboard
- Each feature in its own module under `modules/`
- Shared components in `shared/components/`
- API client and auth only in `infra/`

### Mobile
- Each feature in `features/` with data/domain/presentation layers
- Global providers and services in `core/`

## Code Style

### Python
- Ruff for linting and formatting (replaces black + flake8 + isort)
- Line length: default ruff (88)
- Type hints on all function signatures
- `async def` for all route handlers and DB-touching functions
- Docstrings optional but encouraged for public functions

### TypeScript
- ESLint with TypeScript rules
- Strict TypeScript (`strict: true`)
- Prefer `const` over `let`
- Explicit return types on exported functions
- No `any` type without comment justification

### Dart
- `flutter analyze` must pass
- Prefer `final` for immutable variables
- Use Freezed for data models
- Use `json_serializable` for JSON codegen

## Error Handling

### API
- Use `HTTPException` with appropriate status codes
- Custom error classes in `api/app/core/errors.py`
- Never expose internal stack traces to clients
- Log errors via `api/app/core/logger.py` (structured)

### Dashboard
- TanStack Query error state for server errors
- Toast/notification for user-facing errors
- Error boundaries for catastrophic failures

### Mobile
- Riverpod AsyncValue for loading/error states
- Typed error classes in domain layer
- User-friendly error messages (never raw exceptions)

## API Standards
- Base path: `/api/v1/`
- HTTP methods: GET (read), POST (create), PUT/PATCH (update), DELETE (delete)
- Response envelope: `{ data: T, meta: {}, status: "success" | "error" }`
- Pagination: `{ data: [], meta: { total, page, per_page, pages } }`
- Status codes: 200 (ok), 201 (created), 400 (bad request), 401 (unauthorized), 403 (forbidden), 404 (not found), 422 (validation), 429 (rate limit), 500 (server error)
- Never return 200 for errors

## Frontend Standards
- All API calls via TanStack Query (no raw fetch/axios in components)
- No direct API calls in components — use custom hooks
- Form validation via Zod + react-hook-form
- Loading states always handled (skeleton or spinner)
- Empty states always handled

## Backend Standards
- All DB queries must include tenant scope (`gym_id`)
- All endpoints must declare explicit permission requirements
- All endpoints must have rate limiting
- Input validation via Pydantic schemas
- No raw SQL strings — use SQLModel/SQLAlchemy ORM

## Database Standards
- Table names: `snake_case` plural (e.g., `workout_sets`)
- Column names: `snake_case`
- FK columns: `{entity}_id` (e.g., `gym_id`, `user_id`)
- Always include `created_at`, `updated_at` on main tables
- Soft delete via `deleted_at` or `is_active` where applicable
- Index on all FK columns and common query predicates

## Testing Standards
- API: pytest + async test client
- Dashboard: Playwright for E2E
- Mobile: flutter test (unit + widget)
- Test files colocated with source or in `tests/` mirror
- Tests must be isolated — no shared state between tests
- Mock external services (Redis, external APIs)

## Commit Standards
- Conventional Commits: `type(scope): message`
- Types: `feat`, `fix`, `chore`, `docs`, `refactor`, `test`, `perf`, `ci`
- Scopes: `api`, `dashboard`, `app`, `infra`, `db`
- Subject max 72 chars, imperative mood
- No WIP commits to main/develop

## Branch Standards
- `main` — production-ready
- `develop` — integration branch
- `feature/short-description` — new features
- `fix/short-description` — bug fixes
- `chore/short-description` — maintenance
- Never force-push to `main` or `develop`

## Documentation Standards
- README per sub-project (`api/README.md`, `app/README.md`, `dashboard/README.md`)
- Architecture decisions in `.claude/context/decisions.md` (ADR format)
- Public API auto-documented via FastAPI Swagger
- Inline comments for non-obvious logic only
