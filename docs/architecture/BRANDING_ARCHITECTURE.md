# 🎨 BRANDING ARCHITECTURE — IRONLOG

> **Version:** 1.1 — IMPLEMENTED
> **Date:** 2026-04-12
> **Status:** ✅ Código completo e compilando (Python, TypeScript)
> **Audience:** Engineering Team

---

## 1. OVERVIEW

This document defines the architecture for managing **visual identity** (logos, icons, colors, favicons) across the entire IronLog ecosystem:

- **Dashboard Web** — admin branding per gym (logo, favicon, colors)
- **Mobile App** — app splash logo, launcher icons, theme colors
- **Multi-tenant** — each gym/academy can have its own branding via white-label

### 1.1 Current State

| Component | Status | Notes |
|---|---|---|
| `GymBrandingModel` | ✅ Exists | Has `logo_url` (single), colors, but no app icons or favicon |
| `POST /management/whitelabel/logo` | ✅ Works | Uploads to MinIO at `logos/{gym_id}/{uuid}.{ext}` |
| Dashboard `BrandingModule` | ✅ Works | UI for colors + logo upload |
| Dashboard `useBrandingTheme` | ✅ Works | Fetches branding, caches in `localStorage`, applies CSS vars |
| App `RuntimeBranding` | ✅ Works | Fetches `GET /api/v1/branding/current`, applies theme colors |
| App `IronBranding` | ✅ Works | Static defaults (colors, app name, asset paths) |
| MinIO `StorageService` | ✅ Works | Active in docker-compose, 4 upload endpoints use it |
| User avatar upload | ❌ Stub | Returns fake URL, no MinIO integration |
| App icon management | ❌ Doesn't exist | No model, no endpoint, no UI |
| Favicon management | ❌ Doesn't exist | Dashboard uses static `brand-fallback.svg` |

### 1.2 Target State — ✅ ACHIEVED

| Component | Target | Status |
|---|---|---|
| Dashboard | Upload dashboard logo (1x+2x), favicon, app logo, app icons (batch) | ✅ Implemented |
| App | Dynamically load splash logo + icons from API on boot | ✅ Implemented |
| MinIO | Organized `brands/{gym_id}/` structure with `_manifest.json` | ✅ Implemented |
| Cache | Version-based invalidation via `brand_version` field | ✅ Implemented |
| DB | Extended `GymBrandingModel` with 10 new asset columns | ✅ Migration 010 created |

---

## 2. MINIO STORAGE STRUCTURE

### 2.1 Bucket Layout

```
ironlog-media/                              ← Existing bucket
│
├── brands/                                 ← NEW: per-gym visual identity
│   └── {gym_id}/
│       ├── dashboard/
│       │   ├── logo.png                    ← Dashboard logo (1x)
│       │   ├── logo@2x.png                 ← Dashboard logo (2x / Retina)
│       │   └── favicon.svg                 ← Dashboard favicon
│       │
│       ├── app/
│       │   ├── logo.png                    ← App splash / about screen
│       │   ├── logo@2x.png                 ← App splash (2x)
│       │   ├── icon-1024.png               ← Play Store / App Store
│       │   ├── icon-192.png                ← PWA / Android small
│       │   ├── icon-512.png                ← PWA / Android large
│       │   ├── adaptive-bg.png             ← Android adaptive background
│       │   └── adaptive-fg.png             ← Android adaptive foreground
│       │
│       └── _manifest.json                  ← Version metadata + asset paths
│
├── logos/{gym_id}/{uuid}.{ext}             ← Legacy (keep for backward compat)
├── exercises/{gym_id}/{uuid}.{ext}         ← Existing
├── templates/{gym_id}/{uuid}.{ext}         ← Existing
└── ...other existing prefixes...
```

### 2.2 `_manifest.json`

Generated/updated on **every asset upload**. Serves as single-point discovery:

```json
{
  "version": "v3",
  "updated_at": "2026-04-11T10:30:00Z",
  "gym_id": "gym_abc123",
  "assets": {
    "dashboard_logo": "brands/gym_abc123/dashboard/logo.png",
    "dashboard_logo_2x": "brands/gym_abc123/dashboard/logo@2x.png",
    "app_logo": "brands/gym_abc123/app/logo.png",
    "app_icon_1024": "brands/gym_abc123/app/icon-1024.png",
    "app_icon_192": "brands/gym_abc123/app/icon-192.png",
    "app_icon_512": "brands/gym_abc123/app/icon-512.png",
    "adaptive_bg": "brands/gym_abc123/app/adaptive-bg.png",
    "adaptive_fg": "brands/gym_abc123/app/adaptive-fg.png",
    "favicon": "brands/gym_abc123/dashboard/favicon.svg"
  }
}
```

**Purpose:**
- Single HTTP call discovers ALL asset URLs
- `"version"` change = cache invalidation trigger
- No DB query needed for direct MinIO access (future optimization)

### 2.3 StorageService Extensions

Current `storage.py` has `upload_file()`, `delete_file()`, `_ensure_bucket()`.

**New method needed:**

| Method | Purpose |
|---|---|
| `upload_and_resize(file_bytes, object_name, content_type, sizes=[])` | Upload + auto-generate resized variants via Pillow |
| `update_manifest(gym_id, version, asset_paths)` | Write/update `_manifest.json` for a gym |
| `delete_prefix(prefix)` | Delete all objects under a prefix (for reset-assets) |

---

## 3. DATABASE MODEL

### 3.1 Extended `GymBrandingModel`

```
Table: gym_brandings

Existing columns (no change):
  id, owner_user_id, gym_name, gym_slug, app_name,
  primary_color_hex, secondary_color_hex, logo_url,
  support_url, onboarding_message, is_active,
  created_at, updated_at

NEW columns:
  dashboard_logo_url        VARCHAR | NULL
  dashboard_logo_2x_url     VARCHAR | NULL
  favicon_url               VARCHAR | NULL
  app_logo_url              VARCHAR | NULL
  app_logo_2x_url           VARCHAR | NULL
  app_icon_1024_url         VARCHAR | NULL
  app_icon_192_url          VARCHAR | NULL
  app_icon_512_url          VARCHAR | NULL
  app_adaptive_bg_url       VARCHAR | NULL
  app_adaptive_fg_url       VARCHAR | NULL
  brand_version             VARCHAR | DEFAULT 'v1'
```

### 3.2 Alembic Migration

Create `alembic/versions/010_add_branding_assets_to_gym_brandings.py`:

```
Add columns: dashboard_logo_url, dashboard_logo_2x_url, favicon_url,
app_logo_url, app_logo_2x_url, app_icon_1024_url, app_icon_192_url,
app_icon_512_url, app_adaptive_bg_url, app_adaptive_fg_url, brand_version
```

**Note:** `gym_brandings` table itself has NO dedicated migration (was created via `create_all()`). This migration should ideally also include a `CREATE TABLE IF NOT EXISTS` guard for safety.

---

## 4. API ENDPOINTS

### 4.1 Extended / New Endpoints

| Method | Path | Auth | Request | Response | Description |
|---|---|---|---|---|---|
| `GET` | `/management/branding` | RBAC `branding:read` | — | `BrandingConfigResponse` | Full branding config (extended) |
| `PATCH` | `/management/branding` | RBAC `branding:write` | `BrandingUpdateRequest` | `BrandingConfigResponse` | Partial update (colors, texts) |
| `POST` | `/management/branding/dashboard-logo` | RBAC `branding:write` | multipart: `logo` file | `AssetUploadResponse` | Upload dashboard logo |
| `POST` | `/management/branding/app-logo` | RBAC `branding:write` | multipart: `logo` file | `AssetUploadResponse` | Upload app splash logo |
| `POST` | `/management/branding/app-icons` | RBAC `branding:write` | multipart: `icon_1024`, `icon_192?`, `icon_512?`, `adaptive_bg?`, `adaptive_fg?` | `BatchAssetUploadResponse` | Batch upload app icons |
| `POST` | `/management/branding/favicon` | RBAC `branding:write` | multipart: `favicon` file | `AssetUploadResponse` | Upload favicon |
| `DELETE` | `/management/branding/reset-assets` | RBAC `branding:write` | — | `MessageResponse` | Reset all assets to null |
| `GET` | `/branding/public/{gym_slug}` | Public (read-only) | — | `PublicBrandingResponse` | Public branding (for app boot) |

### 4.2 Upload Endpoint Behavior

Each upload endpoint follows this pattern:

```
1. Validate Content-Type against whitelist
2. Validate file size against limit
3. Read file bytes
4. Upload to MinIO at brands/{gym_id}/{category}/{filename}
5. If icon-1024: auto-resize to 192 and 512 via Pillow
6. Update corresponding DB field on GymBrandingModel
7. Increment brand_version (v1 → v2)
8. Update _manifest.json in MinIO
9. Return asset URL
```

### 4.3 File Validation Rules

| Asset | Max Size | Min Dimensions | Formats | Object Key |
|---|---|---|---|---|
| Dashboard logo | 5 MB | 400×120 | PNG, JPEG, WebP | `brands/{id}/dashboard/logo.png` |
| Dashboard logo 2x | 5 MB | 800×240 | PNG, JPEG, WebP | `brands/{id}/dashboard/logo@2x.png` |
| App logo | 5 MB | 512×512 | PNG, JPEG, WebP | `brands/{id}/app/logo.png` |
| App icon 1024 | 2 MB | 1024×1024 | PNG | `brands/{id}/app/icon-1024.png` |
| App icon 192 | 1 MB | 192×192 | PNG | `brands/{id}/app/icon-192.png` |
| App icon 512 | 1 MB | 512×512 | PNG | `brands/{id}/app/icon-512.png` |
| Adaptive BG | 1 MB | 432×432 | PNG | `brands/{id}/app/adaptive-bg.png` |
| Adaptive FG | 1 MB | 432×432 | PNG | `brands/{id}/app/adaptive-fg.png` |
| Favicon | 512 KB | any | SVG, PNG | `brands/{id}/dashboard/favicon.svg` |

### 4.4 Response Schemas

```python
class AssetUploadResponse(BaseModel):
    success: bool
    asset_type: str       # "dashboard_logo", "app_icon_1024", etc.
    url: str

class BatchAssetUploadResponse(BaseModel):
    success: bool
    uploads: list[AssetUploadResponse]

class BrandingConfigResponse(BaseModel):
    gym_name: str
    gym_slug: str
    app_name: str
    primary_color_hex: str
    secondary_color_hex: str
    dashboard_logo_url: str | None
    dashboard_logo_2x_url: str | None
    favicon_url: str | None
    app_logo_url: str | None
    app_logo_2x_url: str | None
    app_icon_1024_url: str | None
    app_icon_192_url: str | None
    app_icon_512_url: str | None
    app_adaptive_bg_url: str | None
    app_adaptive_fg_url: str | None
    brand_version: str
    support_url: str | None
    onboarding_message: str | None
    is_active: bool
```

---

## 5. CACHE STRATEGY

### 5.1 Dashboard (Browser)

```
Layer: localStorage
Key: branding_cache_v2
Value: { data: BrandingConfigResponse, brand_version: "v2", cached_at: ISO }

Flow:
  1. Read from localStorage on boot → apply immediately
  2. GET /management/branding (async)
  3. If brand_version == cached → skip (304 equivalent)
  4. If brand_version > cached → apply new values, update localStorage
  5. Dispatch CustomEvent("branding-updated") for live reload
```

### 5.2 Mobile App (Flutter)

```
Layer 1: SharedPreferences (URLs + version)
Layer 2: cacheDirectory (downloaded image files)

Keys:
  branding_version → "v3"
  branding_dashboard_logo_url → "https://..."
  branding_app_logo_url → "https://..."
  branding_icon_urls → JSON map of icon URLs

Flow:
  1. On boot: read SharedPreferences → apply immediately
  2. After auth: GET /api/v1/branding/current (async)
  3. If brand_version == cached → skip
  4. If brand_version > cached → download icons to cacheDirectory,
     update SharedPreferences, notify listeners (hot-reload)
  5. Fallback: if API unreachable, use bundled assets
```

### 5.3 Production CDN

```
Layer: Nginx proxy_cache or Cloudflare CDN
Cache TTL: 1h for branding endpoints
Purge: on asset upload (via API hook)

MinIO URLs are direct (no proxy) for assets.
Consider presigned URLs if bucket becomes private in future.
```

---

## 6. VERSIONING

| Rule | Detail |
|---|---|
| `brand_version` format | Simple string: `"v1"`, `"v2"`, `"v3"` |
| Increment trigger | ANY asset upload or PATCH to branding |
| Auto-increment | Server-side in upload endpoints + PATCH endpoint |
| History | NOT stored (MVP). Future: `gym_branding_versions` table |
| Rollback | Manual via dashboard "Reset to defaults" button |

---

## 7. FALLBACK BEHAVIOR

### 7.1 Dashboard

| Scenario | Fallback |
|---|---|
| No `dashboard_logo_url` | `brand-strip` div with first 2 letters of app name (e.g., "IR") |
| No `favicon_url` | `public/brand-fallback.svg` (existing SVG in dashboard) |
| No `primary_color_hex` | `#FF6B35` (IronLog orange) |
| No `secondary_color_hex` | `#0B1220` (IronLog dark navy) |
| API unreachable | Use `localStorage` cache |
| Cache miss + API fail | Hardcoded `BRANDING_DEFAULTS` |

### 7.2 Mobile App

| Scenario | Fallback |
|---|---|
| No `app_logo_url` | `AssetImage("assets/logo.png")` (bundled asset) |
| No icon URLs | Bundled app icons |
| API unreachable on boot | SharedPreferences cache |
| Cache miss + API fail | `IronBranding` static defaults |

---

## 8. ENVIRONMENT VARIABLES

### 8.1 MinIO (already in use)

| Variable | Default | Purpose |
|---|---|---|
| `MINIO_ENDPOINT` | `localhost:9000` | MinIO API address |
| `MINIO_ACCESS_KEY` | `admin` | Access key |
| `MINIO_SECRET_KEY` | `minioadmin123` | Secret key |
| `MINIO_SECURE` | `false` | Use HTTPS |
| `MINIO_DEFAULT_BUCKET` | `ironlog-media` | Bucket name |

These are read inside `storage.py` via `os.getenv()`. **Recommendation:** migrate to pydantic `Settings` in `core/config.py` for consistency (add `MINIO_*` fields to the Settings class).

### 8.2 Docker Compose (already configured)

MinIO service is in `docker-compose.yml`:
- Ports: 9000 (API), 9001 (Console)
- Credentials: `MINIO_ROOT_USER` / `MINIO_ROOT_PASSWORD`
- Health check: `curl -f http://localhost:9000/minio/health/live`

**Missing:** MinIO is NOT in `docker-compose.production.yml`. Production must either:
- Add MinIO service to production compose, OR
- Configure external S3/R2 via new env vars

### 8.3 New env vars to add to `.env.example`

```env
# ── MinIO Storage ──
MINIO_ENDPOINT=localhost:9000
MINIO_ACCESS_KEY=admin
MINIO_SECRET_KEY=minioadmin123
MINIO_SECURE=false
MINIO_DEFAULT_BUCKET=ironlog-media
```

---

## 9. IMPLEMENTATION PHASES — ✅ ALL COMPLETE

| Phase | Scope | Status |
|---|---|---|
| **Phase 1** | Alembic migration + model extension | ✅ `010_add_branding_assets.py` |
| **Phase 2** | Upload endpoints + manifest generation | ✅ `branding.py` 7 endpoints |
| **Phase 3** | Dashboard BrandingModule (5 tabs) | ✅ `BrandingModule.tsx` |
| **Phase 4** | App TenantConfig + branding sync | ✅ `TenantConfig` + providers |
| **Phase 5** | Production readiness (MinIO, env vars) | ✅ docker-compose.prod + config.py |

### Extras implemented:

| Component | Description |
|---|---|
| GamificationModule | 3 tabs: Conquistas (pie chart), Regras XP, Desafios (CRUD) |
| OverviewModule | Engagement stats + Alerts widget |
| Avatar upload | MinIO upload (was stub) |
| Academy selector | Conditional on onboarding (central mode only) |

---

## 10. DECISIONS & TRADE-OFFS

| Decision | Rationale | Alternative Considered |
|---|---|---|
| MinIO as primary storage | Already implemented and working | S3/R2 — defer to production phase |
| `_manifest.json` in MinIO | Single-call asset discovery, no DB needed for URLs | Store all URLs in DB only — extra query per boot |
| `brand_version` as string | Simple, sortable, human-readable | Integer — less readable, same function |
| No version history (MVP) | Simplicity. Future need may justify table | `gym_branding_versions` — more complex, not needed yet |
| Auto-resize via Pillow | Reduces user friction (upload 1 icon, get 3) | Require user to upload all sizes — more friction |
| Direct MinIO URLs (public read) | Simple, no presigned URL overhead | Presigned URLs — more secure, more complexity |
| Extend existing `logo_url` field | Backward compatible. Keep as legacy fallback | Remove `logo_url` — breaking change |

---

## 11. RELATED DOCUMENTS

- [ARCHITECTURE.md](ARCHITECTURE_DETAILED.md) — Overall system architecture
- [DASHBOARD_RESTRUCTURE_PLAN.md](../plans/DASHBOARD_RESTRUCTURE_PLAN.md) — Dashboard gamification + branding UI
- [APP_WHITE_LABEL_PLAN.md](../plans/APP_WHITE_LABEL_PLAN.md) — App multi-tenant adaptation
- [STATUS.md](../product/STATUS.md) — Project progress tracker
