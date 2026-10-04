# Changelog

All notable changes to this project are documented here.
Format based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Security
- Production settings validation now rejects insecure defaults (debug, secret key, MinIO credentials, runtime schema sync).
- Removed committed `app/env/dev.json` (use `dev.json.example`); rotate the exposed tokens.
- CORS methods/headers are now configurable and restricted by default.

### Changed
- Documentation reorganised under `docs/` (`architecture`, `plans`, `product`).
- Android release builds can be signed through `android/key.properties`.
