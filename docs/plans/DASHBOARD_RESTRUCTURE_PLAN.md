# 📊 DASHBOARD RESTRUCTURE PLAN

> **Version:** 1.1 — IMPLEMENTED
> **Date:** 2026-04-12
> **Status:** ✅ Código completo. TypeScript compila sem erros.
> **Audience:** Engineering + Design

---

## 1. CONTEXT

The IronLog Dashboard (`dashboard/`) is a React + TypeScript admin panel for managing gyms/academies. It currently has:

- ✅ 25 React modules across 6 navigation sections
- ✅ 19 management API endpoints
- ✅ RBAC with tenant scoping
- ✅ Basic branding module (colors + single logo upload)
- ✅ Tenant switcher (gym selection)
- ✅ White-label config (gym name, colors, logo_url)

### Initial Gaps (addressed in code)

| Gap | Status |
|---|---|
| Gamification management UI | ✅ Implemented (tabs + mutations) |
| App icon management | ✅ Implemented (`/management/branding/app-icons`) |
| Favicon management | ✅ Implemented (upload + dynamic injection) |
| Branding UI as single flat form | ✅ Reworked to 5 tabs |
| Asset preview | ✅ Implemented |
| Reset-to-defaults | ✅ Implemented (global reset) |
| Engagement-focused overview | ✅ Partially implemented (engagement cards + alerts) |

---

## 2. BRANDING MODULE RESTRUCTURE

### 2.1 Current State

```
BrandingModule.tsx (single form)
├── app_name input
├── gym_name input
├── primary_color_hex color picker
├── secondary_color_hex color picker
├── logo_url input + upload button
├── support_url input
├── onboarding_message textarea
└── Save button
```

### 2.2 Target Structure

```
BrandingModule.tsx (tabbed interface)
│
├── Tab 1: 🎨 Identidade Visual
│   ├── App Name
│   ├── Gym Name
│   ├── Primary Color (picker + hex input)
│   ├── Secondary Color (picker + hex input)
│   ├── Support URL
│   ├── Onboarding Message
│   └── Save Changes
│
├── Tab 2: 🖥️ Logo do Dashboard
│   ├── Logo 1x upload (preview + drag & drop)
│   ├── Logo 2x upload (auto-suggested if not provided)
│   ├── Current logo preview (large)
│   ├── Favicon upload (SVG/PNG)
│   ├── Current favicon preview
│   └── Remove buttons (reset individual asset)
│
├── Tab 3: 📱 Ícones do App
│   ├── App Splash Logo upload (preview)
│   ├── App Icon 1024 upload (Play Store)
│   ├── Auto-generated: 192, 512 previews
│   ├── Android Adaptive: Background upload
│   ├── Android Adaptive: Foreground upload
│   └── Batch upload option (ZIP or multi-file)
│
├── Tab 4: 👁️ Preview
│   ├── Live dashboard preview (how it looks)
│   ├── App splash preview
│   ├── Favicon in browser tab simulation
│   └── Color theme simulation
│
└── Tab 5: ⚙️ Avançado
    ├── Brand version display (e.g., "v7")
    ├── Upload history (last 5 changes)
    ├── Reset all assets to default
    ├── Export branding config (JSON)
    └── Import branding config (JSON)
```

### 2.3 UI/UX Guidelines

| Principle | Application |
|---|---|
| **Progressive disclosure** | Basic tab first, advanced features hidden |
| **Visual feedback** | Image preview immediately after upload |
| **Undo safety** | "Reset to default" requires confirmation dialog |
| **Contextual help** | Tooltips explaining each icon's purpose and size |
| **Live preview** | Side-by-side: current branding vs changes |
| **Performance** | Upload progress bar, loading states, error messages |

---

## 3. DASHBOARD AS ENGAGEMENT CENTER

The dashboard itself should feel like a **fitness product**, not just an admin panel.

### 3.1 Dashboard Home Page — Current vs Target

**Current:** Generic stats cards (total users, workouts, etc.)

**Target:** Engagement-focused landing page:

```
┌─────────────────────────────────────────────────────────────────┐
│  Welcome, Admin                               [🔔] [👤 Profile]│
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐           │
│  │ 🏋️ Ativos    │ │ 🔥 Streak    │ │ ⭐ NPS Score  │           │
│  │ 847 esta sem │ │ Médio: 6.2d  │ │ 72 (Bom)     │           │
│  │ ↑ 12% vs ante│ │ ↑ 0.8 vs ante│ │ ↑ 3 vs ante  │           │
│  └──────────────┘ └──────────────┘ └──────────────┘           │
│                                                                 │
│  ┌─────────────────────────────────────────────────────┐       │
│  │ 📊 Weekly Activity Heatmap                           │       │
│  │  [████░░░████████░░████░███████░░░██████]          │       │
│  │   Seg  Ter  Qua  Qui  Sex  Sáb  Dom                  │       │
│  └─────────────────────────────────────────────────────┘       │
│                                                                 │
│  ┌───────────────────────┐  ┌──────────────────────────┐       │
│  │ 🏆 Top 3 This Week    │  │ ⚠️ Alerts                │       │
│  │ 🥇 João S. — 5 treinos│  │ • 3 accounts pending     │       │
│  │ 🥈 Maria L. — 4 treinos│  │ • Premium expires: 12   │       │
│  │ 🥉 Pedro A. — 4 treinos│  │ • 2 GDPR requests        │       │
│  └───────────────────────┘  └──────────────────────────┘       │
│                                                                 │
│  ┌─────────────────────────────────────────────────────┐       │
│  │ 📈 Growth Trend (last 30 days)                       │       │
│  │  Line chart: users, workouts, premium conversions   │       │
│  └─────────────────────────────────────────────────────┘       │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### 3.2 Gamification Management Module (NEW)

A new module for managing gym gamification:

```
GamificationModule.tsx
│
├── XP Configuration
│   ├── Base XP per workout (default: 50)
│   ├── Duration bonus thresholds
│   ├── Streak milestone bonuses
│   └── Save XP Rules
│
├── Level Configuration
│   ├── Level titles and XP thresholds
│   ├── Visual preview of level progression
│   └── Save Level Rules
│
├── Achievement Management
│   ├── List of all achievements (CRUD)
│   ├── Create new achievement
│   │   ├── Title, description, icon
│   │   ├── Condition type (workout count, streak, volume, etc.)
│   │   ├── Condition value
│   │   ├── XP reward
│   │   └── Active/Inactive toggle
│   └── Bulk import/export achievements
│
├── Challenge Management
│   ├── Active challenges list
│   ├── Create challenge
│   │   ├── Title, description
│   │   ├── Type: weekly / monthly / custom
│   │   ├── Target (e.g., 5 workouts/week)
│   │   ├── XP bonus reward
│   │   ├── Start/end dates
│   │   ├── Scope: gym-only or global
│   │   └── Save Challenge
│   └── Challenge results (leaderboard per challenge)
│
└── Analytics
    ├── XP distribution chart
    ├── Level distribution chart
    ├── Achievement unlock rate
    └── Challenge participation rate
```

---

## 4. TECHNICAL CHANGES

### 4.1 Files to Modify

| File | Change | Priority |
|---|---|---|
| `src/modules/branding/BrandingModule.tsx` | Complete restructure with tabs | P0 |
| `src/shared/hooks/useBrandingTheme.ts` | Cache v2, favicon support, version check | P0 |
| `src/shared/ui/Layout.tsx` | Dynamic favicon injection, logo 2x support | P0 |
| `src/shared/theme/branding.ts` | New payload fields (icon URLs, brand_version) | P0 |
| `src/infra/api.ts` | No change needed (already handles multipart) | — |
| `src/modules/gamification/GamificationModule.tsx` | NEW: gamification management | P1 |

### 4.2 New Components

| Component | Purpose |
|---|---|
| `AssetUploader.tsx` | Reusable drag-and-drop file upload with preview |
| `ImagePreview.tsx` | Image preview with dimensions display |
| `ColorPicker.tsx` | Improved color picker (hex + visual) |
| `BrandingPreview.tsx` | Live preview of dashboard with current branding |
| `TabNavigation.tsx` | Tab bar for branding sections |
| `ConfirmDialog.tsx` | Confirmation for destructive actions (reset) |
| `ToastNotification.tsx` | Success/error toasts for upload operations |

### 4.3 API Integration

The dashboard already calls:
- `GET /management/whitelabel` → extend to `GET /management/branding`
- `PATCH /management/whitelabel` → extend to `PATCH /management/branding`
- `POST /management/whitelabel/logo` → keep as-is (legacy), add new endpoints

New API calls needed:
- `POST /management/branding/dashboard-logo`
- `POST /management/branding/app-logo`
- `POST /management/branding/app-icons`
- `POST /management/branding/favicon`
- `DELETE /management/branding/reset-assets`

### 4.4 useBrandingTheme Hook — Cache v2

```typescript
// Current: branding_cache_v1 (only colors + logo_url)
// Target: branding_cache_v2 (all asset URLs + brand_version)

interface BrandingCache {
  data: BrandingConfigResponse;
  brand_version: string;
  cached_at: string; // ISO timestamp
}

// On boot:
// 1. Read cache from localStorage
// 2. Apply CSS vars + logo immediately
// 3. Fetch /management/branding
// 4. Compare brand_version → update if newer
// 5. Dispatch event for live reload
```

---

## 5. FAVICON DYNAMIC INJECTION

Currently the dashboard uses a static favicon from `public/brand-fallback.svg`.

**Implementation:**

```typescript
// In Layout.tsx or a dedicated FaviconInjector component
useEffect(() => {
  if (branding.favicon_url) {
    let link = document.querySelector("link[rel~='icon']") as HTMLLinkElement;
    if (!link) {
      link = document.createElement('link');
      link.rel = 'icon';
      document.head.appendChild(link);
    }
    link.href = branding.favicon_url;
  }
}, [branding.favicon_url]);
```

---

## 6. IMPLEMENTATION ORDER

### Sprint 1 — Branding UI (P0)

| # | Task | Est. Effort |
|---|---|---|
| 1 | Create tabbed layout structure | Low |
| 2 | Tab 1: Identidade Visual (reorganize existing form) | Low |
| 3 | Tab 2: Logo do Dashboard (1x + 2x + favicon upload) | Medium |
| 4 | Tab 3: Ícones do App (multi-file upload) | Medium |
| 5 | Tab 4: Preview (live dashboard preview) | Medium |
| 6 | Tab 5: Avançado (version, reset, export/import) | Low |
| 7 | AssetUploader reusable component | Medium |
| 8 | Connect to new API endpoints | Medium |
| 9 | Update useBrandingTheme to cache v2 | Low |
| 10 | Dynamic favicon injection in Layout | Low |

### Sprint 2 — Gamification Management (P1)

| # | Task | Est. Effort |
|---|---|---|
| 11 | GamificationModule shell + navigation | Low |
| 12 | XP Rules configuration UI | Medium |
| 13 | Achievement CRUD | High |
| 14 | Challenge management UI | High |
| 15 | Analytics charts | Medium |

### Sprint 3 — Dashboard Home Engagement (P1)

| # | Task | Est. Effort |
|---|---|---|
| 16 | Redesign dashboard home with stats cards | Medium |
| 17 | Weekly activity heatmap | Medium |
| 18 | Top 3 leaderboard widget | Low |
| 19 | Alerts widget | Low |
| 20 | Growth trend chart | Medium |

---

## 7. ACCEPTANCE CRITERIA

### Branding Module

- [x] Admin can upload dashboard logo (1x and 2x) with live preview
- [x] Admin can upload favicon and see it update in browser tab
- [x] Admin can upload app splash logo and icons (batch)
- [x] Admin can reset individual assets or all assets
- [x] Brand version increments after each change
- [x] Export/import branding config as JSON (identity-only import)
- [x] All uploads validate file type and size
- [x] Error states show clear messages

### Gamification Module

- [x] Admin can view/edit XP rules
- [ ] Admin can CRUD achievements
- [ ] Admin can create/manage challenges
- [ ] Admin can view analytics (XP, levels, achievements)

### Dashboard Home

- [x] Shows key engagement metrics at a glance
- [x] Weekly activity heatmap renders correctly
- [ ] Top 3 leaderboard shows current week data
- [x] Alerts show actionable items
- [x] Growth trend chart shows 7-day data

---

## 8. RELATED DOCUMENTS

- [BRANDING_ARCHITECTURE.md](../architecture/BRANDING_ARCHITECTURE.md) — Storage and API architecture
- [APP_WHITE_LABEL_PLAN.md](APP_WHITE_LABEL_PLAN.md) — App multi-tenant adaptation
- [DASHBOARD_PLAN.md](DASHBOARD_PLAN.md) — Original dashboard plan (historical)
- [STATUS.md](../product/STATUS.md) — Project progress tracker
