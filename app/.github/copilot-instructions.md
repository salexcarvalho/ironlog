# IronLog Project Guidelines

## Stack and Scope
- Flutter app (Dart) with Riverpod, GoRouter, Drift (SQLite), Freezed, and json_serializable.
- Follow existing feature-first + clean architecture structure in `lib/features/` and shared layers in `lib/core/` + `lib/shared/`.
- Primary locale: `pt_BR` (Portuguese – Brazil); see `lib/core/i18n/app_i18n.dart`.

## Build and Test
Run commands from repository root.

1. Install dependencies: `flutter pub get`
2. Generate code: `dart run build_runner build --delete-conflicting-outputs`
3. Analyze: `flutter analyze`
4. Check formatting: `dart format --set-exit-if-changed .`
5. Run tests: `flutter test`

Useful variants:
- Watch codegen during development: `dart run build_runner watch --delete-conflicting-outputs`
- Run app with env file: `flutter run --dart-define-from-file=env/dev.json`

## Architecture
- Features under `lib/features/<feature>/` split into `data/`, `domain/`, and `presentation/`. Presentation-only features omit `data/` and `domain/`.
- App-wide infrastructure:
  - `lib/shared/di/providers.dart` — all Riverpod providers (DI wiring)
  - `lib/shared/router/app_router.dart` — GoRouter routes and guards
  - `lib/shared/database/app_database.dart` — Drift schema (12 tables)
- Domain repository contracts in `domain/repositories/`; implementations in `data/repositories/`.
- **No explicit Use Cases** — presentation widgets call repositories directly via Riverpod providers.
- Domain entities are **plain Dart classes** (not Freezed); API/serializable data models use Freezed + json_serializable.

## Conventions
- Prefer relative imports within `lib/` (lint-enforced).
- Always declare return types (lint-enforced).
- Use single quotes (lint-enforced).
- Ignore generated files for manual edits: `*.g.dart` and `*.freezed.dart`.
- Keep providers centralized in `lib/shared/di/providers.dart` following the existing `*Provider` naming pattern.
- For async/error flows use `FailureOr<T>` (`Either<Failure, T>` from `dartz`) — type alias in `lib/core/types/types.dart`; failure subtypes in `lib/core/errors/failures.dart`.
- Presentation screens extend `ConsumerStatefulWidget` for stateful UI; use `ConsumerWidget` for simple stateless widgets.

## Code Generation Rules
- Freezed unions use `type` as discriminator and Pascal case values (configured in `build.yaml`).
- json_serializable uses `explicit_to_json: true` and `include_if_null: false` (configured in `build.yaml`).
- Drift targets SQLite with modules `fts5` and `json1` (configured in `build.yaml`).

## Testing
- Tests in `test/unit/` (unit) and `test/widget/` (widget/integration).
- Use `mocktail` for mocking; `fake_async` for time-dependent tests.
- Use Riverpod `ProviderContainer` with `overrides` for isolated provider testing.

## Environment and Runtime Flags
- Use `env/dev.json` with `--dart-define-from-file` for local env values.
- Compile-time flags: `ENABLE_CLOUD_SYNC`, `API_BASE_URL`, `API_AUTH_TOKEN`, `API_SYNC_PREMIUM` (accessed via `lib/core/config/app_env.dart`).
- Premium flow uses `USE_REVENUECAT` + `REVENUECAT_API_KEY`; if unset, `PremiumRepositoryStub` is used automatically.
- Do not hardcode secrets in source.

## Known Gotchas
- If generated files are stale/missing, rerun build_runner before debugging compile issues.
- Router redirects depend on provider state in `lib/shared/router/app_router.dart`; preserve onboarding/auth guard behavior when changing routes.
- `databaseProvider` must be overridden in `ProviderScope` with a real `AppDatabase` instance (or test double in tests) — it has no default.
- Keep changes in line with CI steps in `.github/workflows/ci.yml` (analyze, format check, tests, Android/iOS build).

## References
- Product and setup overview: `README.md`
- Lint rules: `analysis_options.yaml`
- Codegen configuration: `build.yaml`
- CI pipeline: `.github/workflows/ci.yml`
