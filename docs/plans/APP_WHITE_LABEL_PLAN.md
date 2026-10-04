# 🏢 APP WHITE-LABEL PLAN

> **Version:** 1.1 — IMPLEMENTED
> **Date:** 2026-04-12
> **Status:** ✅ Código completo. Dart compila sem erros.
> **Audience:** Engineering Team (Flutter)

---

## 1. CONTEXT

The IronLog Flutter app currently supports:

- ✅ `RuntimeBranding` — dynamic colors and app name from API
- ✅ `IronBranding` — static defaults
- ✅ `AppTheme.dark(branding:)` — theme accepts branding parameter
- ✅ `GET /api/v1/branding/current` — fetch branding per tenant
- ✅ Branding loaded on login and applied to theme

### Initial Gaps (now addressed in code)

| Gap | Status |
|---|---|
| Distinction between CENTRAL and WHITE-LABEL modes | ✅ Implemented via `TenantConfig` |
| `TenantConfig` singleton as source of truth | ✅ Implemented |
| Env-based gym binding (`ACADEMY_SLUG`) | ✅ Implemented |
| Icon download/caching by `brand_version` | ✅ Implemented (`BrandAssetsManager`) |
| Academy selector conditional by mode | ✅ Implemented (central only) |
| Go-live validation of per-academy builds | 🚧 Pending validation |

---

## 2. TWO MODELS OF OPERATION

### 2.1 Central Mode (Default)

```
┌───────────────────────────────────────────────┐
│              IRONLOG APP (CENTRAL)             │
├───────────────────────────────────────────────┤
│                                               │
│  • Branding: IronLog padrão                   │
│  • Logo: assets/logo.png (bundled)            │
│  • Cores: #FF6B35 + #0B1220                   │
│  • academy_id: null (não vinculado)           │
│  • Usuário escolhe academia no onboarding     │
│  • Ranking: Global + por academia             │
│  • Desafios: Globais + da academia            │
│  • Dashboard: seletor de academia visível     │
│                                               │
│  Build: flutter build (sem dart-define)       │
│                                               │
└───────────────────────────────────────────────┘
```

### 2.2 White-Label Mode (Academy-Bound)

```
┌───────────────────────────────────────────────┐
│         ACADEMY APP (WHITE-LABEL)              │
├───────────────────────────────────────────────┤
│                                               │
│  • Branding: Custom (da academia)             │
│  • Logo: API ou bundled (custom)              │
│  • Cores: Custom (da academia)                │
│  • academy_id: TRAVADO no build               │
│  • Sem seleção de academia                    │
│  • Ranking: apenas interno da academia        │
│  • Desafios: apenas da academia               │
│  • Dashboard: sem seletor de academia         │
│                                               │
│  Build: flutter build --dart-define=          │
│         ACADEMY_SLUG=nome-da-academia         │
│                                               │
└───────────────────────────────────────────────┘
```

---

## 3. CONFIGURATION RESOLUTION

### 3.1 Resolution Order (Priority)

```
┌────────────────────────────────────────────────────────────┐
│              TENANT CONFIG RESOLUTION                       │
├────────────────────────────────────────────────────────────┤
│                                                            │
│  1. --dart-define ACADEMY_SLUG="nome"     (BUILD TIME)    │
│     ↓                                                       │
│     Se definido → lê assets/config/{slug}.json             │
│     ↓                                                       │
│     Se arquivo existe → GET /branding/public/{slug}        │
│     ↓                                                       │
│     Sucesso → Modo White-Label com config remota           │
│                                                            │
│  2. Se NENHUM dart-define → Modo Central                   │
│     ↓                                                       │
│     Usa IronBranding defaults                              │
│     ↓                                                       │
│     Pós-login: aplica branding da academia do usuário      │
│                                                            │
└────────────────────────────────────────────────────────────┘
```

### 3.2 `tenant_config.json` (Bundle)

Location: `assets/config/{academy_slug}.json`

```json
{
  "mode": "whitelabel",
  "academy_id": "gym_abc123",
  "academy_slug": "ironfit-academy",
  "app_name": "IronFit Academy",
  "display_name": "IronFit",
  "primary_color": "#1DB954",
  "secondary_color": "#121212",
  "api_base_url": "https://api.ironlog.app",
  "features": {
    "show_academy_selector": false,
    "ranking_scope": "academy_only",
    "challenges_scope": "academy_only"
  }
}
```

### 3.3 `TenantConfig` Singleton

```
TenantConfig
│
├── mode: TenantMode (central | whitelabel)
├── academyId: String?
├── academySlug: String?
├── appName: String
├── displayName: String
├── primaryColor: Color
├── secondaryColor: Color
├── apiBaseUrl: String
├── features: TenantFeatures
│
├── static resolve() → Future<TenantConfig>
│   ├─ Tenta const String.fromEnvironment('ACADEMY_SLUG')
│   ├─ Se existe: carrega JSON do bundle
│   ├─ Se existe: fetch remoto
│   └─ Fallback: central mode
│
├── bool isWhitelabel()
├── bool isCentral()
├── String? getAcademyId()
├── bool showAcademySelector()
├── RankingScope getRankingScope()
└── ChallengeScope getChallengeScope()
```

**Key principle:** This is the **single source of truth** for tenant behavior. No widget should check `dart-define` directly. All tenant logic flows through this singleton.

---

## 4. BOOT SEQUENCE

### 4.1 Current Boot Flow

```
main()
  │
  ├─ WidgetsFlutterBinding.ensureInitialized()
  ├─ LocalStorage.init()
  ├─ AuthSessionStorage.restore()
  ├─ _initializeCloudSync()
  ├─ Database init
  ├─ Provider overrides
  └─ runApp(MyApp())
       └─ Router → guard checks authSession
```

### 4.2 Target Boot Flow

```
main()
  │
  ├─ WidgetsFlutterBinding.ensureInitialized()
  │
  ├─ 1. LocalStorage.init()
  │
  ├─ 2. TenantConfig.resolve()          ← NEW
  │     ├─ Lê dart-define
  │     ├─ Carrega JSON do bundle
  │     └─ Fetch remoto (se whitelabel)
  │     └─ Aplica configurações globais
  │
  ├─ 3. RuntimeBrandingNotifier.init(tenantConfig)
  │     ├─ Se whitelabel → aplica branding da academia
  │     └─ Se central → aplica IronBranding defaults
  │
  ├─ 4. AuthSessionStorage.restore()
  │     ├─ Se sessão existe → override branding com user's academy
  │     └─ Se não existe → mantém branding do TenantConfig
  │
  ├─ 5. _initializeCloudSync()
  │
  ├─ 6. Database init + seed
  │
  ├─ 7. Provider overrides
  │     ├─ tenantConfigProvider ← TenantConfig.instance
  │     ├─ brandingProvider ← RuntimeBrandingNotifier
  │     └─ authSessionProvider ← restored or null
  │
  └─ 8. runApp(MyApp())
       └─ Router → guard checks authSession
            └─ AppTheme reads branding from provider
```

---

## 5. CODE ORGANIZATION

### 5.1 New File Structure

```
lib/core/
├── config/
│   ├── app_env.dart              ← Existing (ENABLE_CLOUD_SYNC, etc.)
│   ├── tenant_config.dart        ← NEW: TenantConfig singleton
│   ├── tenant_mode.dart          ← NEW: enum (central | whitelabel)
│   └── tenant_features.dart      ← NEW: feature flags per tenant
│
├── branding/
│   ├── iron_branding.dart        ← Existing (static defaults)
│   ├── runtime_branding.dart     ← Existing (extend with version + icons)
│   └── brand_assets_manager.dart ← NEW: download/cache icons
│
└── theme/
    └── app_theme.dart            ← Existing (already accepts branding)

assets/
└── config/                       ← NEW directory
    ├── ironfit-academy.json      ← Per-academy config (optional)
    ├── musclehouse.json
    └── ...
```

### 5.2 Files to Modify

| File | Change | Priority |
|---|---|---|
| `core/config/tenant_config.dart` | NEW: singleton with resolution logic | P0 |
| `core/config/tenant_mode.dart` | NEW: enum | P0 |
| `core/config/tenant_features.dart` | NEW: feature flags | P0 |
| `core/branding/runtime_branding.dart` | Extend: brand_version, icon URLs, download logic | P0 |
| `core/branding/brand_assets_manager.dart` | NEW: icon download + cache management | P0 |
| `main.dart` | Add TenantConfig.resolve() to boot sequence | P0 |
| `shared/di/providers.dart` | Add tenantConfigProvider | P0 |
| `features/auth/presentation/screens/login_screen.dart` | Remove Facebook/Apple buttons (per prior analysis) | P1 |
| `features/onboarding/...` | Conditionally show academy selector | P0 |
| `features/home/...` | Adapt dashboard per mode (ranking scope, branding) | P1 |

### 5.3 Anti-Pattern to Avoid

```dart
// ❌ BAD: Scattering tenant checks everywhere
Widget build(BuildContext context) {
  const slug = String.fromEnvironment('ACADEMY_SLUG');
  if (slug.isNotEmpty) {
    // whitelabel logic
  } else {
    // central logic
  }
}

// ✅ GOOD: Single source of truth
Widget build(BuildContext context) {
  final tenant = ref.watch(tenantConfigProvider);
  if (tenant.isWhitelabel()) {
    // whitelabel logic
  } else {
    // central logic
  }
}
```

---

## 6. DASHBOARD (APP) ADAPTATION

### 6.1 Home Screen per Mode

| Section | Central Mode | White-Label Mode |
|---|---|---|
| **Header** | "IronLog" logo + academy selector | Academy logo (custom) + academy name |
| **Colors** | Orange `#FF6B35` + Navy `#0B1220` | Academy colors |
| **User header** | Standard | Standard (theme from branding) |
| **Streak** | Same | Same |
| **CTA** | "Registrar treino" | "Registrar treino" |
| **Ranking** | Toggle: Global / This Academy | This Academy only (no toggle) |
| **Character** | Standard IronLog | Standard (future: custom skin) |
| **Achievements** | All achievements | All achievements |
| **Challenges** | Global + academy challenges | Academy challenges only |
| **Summary** | Global stats | Academy stats |

### 6.2 Academy Selector Widget

Only visible in **Central Mode**:

```
┌─────────────────────────────────────────┐
│ 🏋️ IronLog                             │
│                                         │
│ Sua academia: [IronFit Academy    ▼]   │
│                                         │
│ ou treine sem vínculo                  │
│                                         │
│ [ Continuar ]                           │
└─────────────────────────────────────────┘
```

In White-Label Mode: this widget is replaced by a simple branding header.

---

## 7. BRANDING SYNC (POST-LOGIN)

```
Login successful
  │
  ├─ AuthSession created
  │
  ├─ GET /api/v1/branding/current (with X-Gym-Id if user has gym)
  │     ├─ Success → compare brand_version with cached
  │     │     ├─ Same → use cache
  │     │     └─ Different → download new assets, update cache
  │     └─ Fail → use cache or defaults
  │
  ├─ RuntimeBrandingNotifier.update(remoteBranding)
  │     ├─ Update colors
  │     ├─ Update app name
  │     ├─ Update logo URLs
  │     └─ Update icon URLs
  │
  ├─ BrandAssetsManager.downloadMissing()
  │     ├─ Download missing icons to cacheDirectory
  │     └─ Update SharedPreferences with paths
  │
  └─ notifyListeners() → hot-reload theme
```

### 7.1 Icon Caching Strategy

```
SharedPreferences stores:
  branding_version → "v3"
  branding_icon_cache_paths → JSON map:
    {
      "icon_1024": "/data/.../cache/icon_1024_v3.png",
      "icon_192": "/data/.../cache/icon_192_v3.png",
      ...
    }

cacheDirectory stores:
  icon_1024_v3.png
  icon_192_v3.png
  icon_512_v3.png
  ...

On brand_version change:
  1. Download new icons from URLs
  2. Save to cacheDirectory with new version suffix
  3. Update SharedPreferences
  4. Delete old version files (cleanup)
```

---

## 8. BUILD CONFIGURATION

### 8.1 Central Mode Build

```bash
# Standard build — no academy binding
flutter build apk --release
flutter build appbundle --release
```

### 8.2 White-Label Build (Per Academy)

```bash
# Build for a specific academy
flutter build apk --release \
  --dart-define=ACADEMY_SLUG=ironfit-academy

# Build for another academy
flutter build apk --release \
  --dart-define=ACADEMY_SLUG=musclehouse

# iOS
flutter build ios --release \
  --dart-define=ACADEMY_SLUG=ironfit-academy
```

### 8.3 CI/CD Pipeline (Future)

```yaml
# Example: build APKs for all configured academies
build-academy-apps:
  script:
    - for slug in $(cat academies.txt); do
        flutter build apk --release --dart-define=ACADEMY_SLUG=$slug
        mv build/app/outputs/flutter-apk/app-release.apk \
           build/app/outputs/flutter-apk/ironlog-${slug}.apk
      done
  artifacts:
    paths:
      - build/app/outputs/flutter-apk/ironlog-*.apk
```

---

## 9. SPLASH SCREEN

### 9.1 Current State

Flutter splash screen uses bundled assets. No customization per academy.

### 9.2 Target State

```
Splash screen flow:

1. App boot → native splash screen (bundled, immediate)
   - Central mode: IronLog logo
   - White-label mode: academy logo (bundled per-academy)

2. Flutter engine ready → custom splash widget
   - Reads TenantConfig
   - If whitelabel: show academy logo (NetworkImage or bundled)
   - If central: show IronLog logo
   - Shows "Carregando..." progress

3. Auth check → redirect to login/onboarding/home
```

### 9.3 Bundled Fallback

Each white-label build should include the academy's logo as a bundled asset:

```
assets/
├── logos/
│   ├── ironfit-academy.png    ← Bundled for ironfit-academy build
│   ├── musclehouse.png        ← Bundled for musclehouse build
│   └── ironlog.png            ← Default for central mode
```

---

## 10. ENVIRONMENT VARIABLES

### 10.1 Build-Time (dart-define)

| Variable | Type | Required | Description |
|---|---|---|---|
| `ACADEMY_SLUG` | String | No | If set, enables white-label mode |
| `API_BASE_URL` | String | No | Overrides default API URL |

### 10.2 Runtime (SharedPreferences / API)

| Key | Source | Description |
|---|---|---|
| `tenant_config` | API / Bundle | Full tenant configuration JSON |
| `branding_version` | API | Current brand version string |
| `branding_icon_cache_paths` | Local | Map of cached icon file paths |
| `branding_app_logo_url` | API | Cached app logo URL |

### 10.3 Update `.env.example` (API side)

Add MinIO vars (see `BRANDING_ARCHITECTURE.md`).

---

## 11. IMPLEMENTATION ORDER

### Sprint 1 — Foundation (P0)

| # | Task | Impact |
|---|---|---|
| 1 | Create `TenantConfig` singleton with resolution logic | Core |
| 2 | Create `tenant_mode.dart` enum | Core |
| 3 | Create `tenant_features.dart` | Core |
| 4 | Create `assets/config/` directory with sample config | Config |
| 5 | Extend `RuntimeBranding` with brand_version + icon URLs | Branding |
| 6 | Create `BrandAssetsManager` (download + cache icons) | Branding |
| 7 | Update `main.dart` boot sequence | Boot |
| 8 | Add `tenantConfigProvider` to providers.dart | DI |

### Sprint 2 — UI Adaptation (P0)

| # | Task | Impact |
|---|---|---|
| 9 | Create `AcademySelectorWidget` (central mode only) | Onboarding |
| 10 | Hide academy selector in white-label mode | Onboarding |
| 11 | Update home screen to read branding from provider | Dashboard |
| 12 | Update ranking scope per mode | Dashboard |
| 13 | Update challenges scope per mode | Dashboard |
| 14 | Update header/logo per branding | Dashboard |

### Sprint 3 — Build & Splash (P1)

| # | Task | Impact |
|---|---|---|
| 15 | Bundle per-academy logos in `assets/logos/` | Splash |
| 16 | Custom splash widget with branding | Splash |
| 17 | Build scripts for per-academy APKs | CI/CD |
| 18 | Test central mode end-to-end | QA |
| 19 | Test white-label mode end-to-end | QA |

---

## 12. ACCEPTANCE CRITERIA

### TenantConfig

- [x] `TenantConfig.resolve()` correctly detects dart-define vs central mode
- [x] Bundle config JSON is loaded when present
- [x] Remote API branding is fetched when slug is defined
- [x] Fallback to central mode when no config found
- [x] No `dart-define` checks outside `TenantConfig`

### Branding

- [x] App theme updates when branding changes (colors, name)
- [x] App splash logo displays custom academy logo when available (intro/login hero)
- [x] Icons are downloaded and cached on brand_version change
- [x] Old icon cache is cleaned up on version change
- [x] Offline fallback uses cached or bundled assets

### Dashboard

- [x] Central mode shows academy selector
- [x] White-label mode hides academy selector
- [x] Ranking shows global + local in central mode (API scope implemented; UI scope param wired)
- [x] Ranking shows only local in white-label mode (API scope implemented; UI scope param wired)
- [x] All widgets use branding from provider (remaining hardcoded strings/assets removed)

### Build

- [ ] Central mode build produces standard IronLog APK
- [ ] White-label build produces academy-branded APK
- [ ] Each academy APK has correct logo, colors, and name

---

## 13. MIGRATION NOTES

### What Changes

| Area | Before | After |
|---|---|---|
| Branding resolution | Scattered in main.dart + auth | Centralized in TenantConfig |
| Theme colors | IronBranding only | TenantConfig → RuntimeBranding → AppTheme |
| Academy selection | Onboarding only | Conditional (central mode only) |
| Icon management | Non-existent | BrandAssetsManager with cache |

### What Stays the Same

| Area | Reason |
|---|---|
| `AppTheme.dark(branding:)` | Already well-designed, just feed it better data |
| Database schema | No changes to local DB needed |
| Auth flow | Token flow unchanged, only branding overlay |
| Workout logging | Completely independent of branding |
| Gamification logic | XP, levels, streaks unchanged |

---

## 14. RELATED DOCUMENTS

- [BRANDING_ARCHITECTURE.md](../architecture/BRANDING_ARCHITECTURE.md) — Storage and API architecture
- [DASHBOARD_RESTRUCTURE_PLAN.md](DASHBOARD_RESTRUCTURE_PLAN.md) — Dashboard UI restructure
- [ARCHITECTURE.md](../architecture/ARCHITECTURE_DETAILED.md) — Overall system architecture
- [APP_PLAN.md](APP_PLAN.md) — App feature plan
- [STATUS.md](../product/STATUS.md) — Project progress tracker
