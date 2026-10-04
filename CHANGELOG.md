# Changelog

All notable changes to this project are documented here.
Format based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Security
- Production settings validation now rejects insecure defaults (debug, secret key, MinIO credentials, runtime schema sync).
- Removed committed `app/env/dev.json` (use `dev.json.example`); rotate the exposed tokens.
- CORS methods/headers are now configurable and restricted by default.

### Fixed
- `/management/overview` returned 500 in the first days of a month (invalid `replace(day=...)`); week/month boundaries are now computed correctly.
- `/sync/*` and `/admin/*` endpoints crashed when rate-limit headers were enabled (missing `response` parameter).
- Test suite no longer depends on execution order or shared cookies (27 failing tests → 0).

### Changed
- Split the 3.7k-line `management` router into a package of domain modules (API surface unchanged).
- API dependencies: removed unused packages (celery, scikit-learn, numpy, boto3), added pinned lockfiles (`requirements*.lock`), Docker builds are reproducible.
- CI: updated GitHub Actions (artifact v3 is no longer supported), added concurrency, least-privilege permissions, pip/npm audit and CodeQL; ruff/format now pass.
- Dashboard: route-level code splitting; removed duplicated `BrandingModule`.
- Documentation reorganised under `docs/` (`architecture`, `plans`, `product`).
- Android release builds can be signed through `android/key.properties`.
