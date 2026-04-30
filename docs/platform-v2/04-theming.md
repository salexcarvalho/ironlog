# #4 — Dark/light theme via design tokens

## Goal

Replace hard-coded Tailwind color utilities (`bg-white`, `text-gray-900`,
`border-gray-200`, …) with semantic tokens backed by CSS variables, so the
dashboard supports a runtime light/dark switch without per-component edits.

## Scope

**In:**
- A `:root` palette and a `[data-theme="dark"]` override in
  `dashboard/src/index.css` (or equivalent) defining tokens like
  `--color-bg`, `--color-surface`, `--color-fg`, `--color-fg-muted`,
  `--color-border`, `--color-accent`, plus state colors.
- `tailwind.config.ts` extended so `bg-surface`, `text-fg`, `border-border`,
  etc. resolve to the CSS variables.
- A `ThemeProvider` (React context) that:
  - reads the user's saved preference from `localStorage`,
  - falls back to `prefers-color-scheme`,
  - sets `data-theme` on `<html>`.
- A toggle in the user menu / topbar.
- Component sweep replacing literal color classes with token classes across
  `dashboard/src/**/*.tsx`.

**Out:**
- Per-component re-design. Keep visual parity in light mode; dark mode just
  needs to be readable, not bespoke.
- Theme persistence on the server. `localStorage` is sufficient for now.

## Dependencies

- Should land **before #6 (mobile)** so the responsive sweep doesn't have to
  touch the same files twice.

## Acceptance criteria

- [ ] No `bg-white|gray-…|slate-…|zinc-…|neutral-…` classes remain in
      application components (utility/dev pages may be excluded). Enforced
      by an ESLint rule or a CI grep gate.
- [ ] Toggling theme updates every screen without reload.
- [ ] Charts (Recharts) read colors from CSS variables via a small helper.
- [ ] Lighthouse contrast audit passes in both themes on `/overview`,
      `/clientes`, `/exercicios`, login.
- [ ] No FOUC: the initial `data-theme` is set in `index.html` from a tiny
      inline script before React mounts.

## PR breakdown

1. **PR 4.1 — tokens + Tailwind config + ThemeProvider + toggle.** No
   component edits yet; verify infra works on a single demo page.
2. **PR 4.2 — sweep "shell" components.** Topbar, sidebar, layout, modals,
   buttons, inputs, cards from `shared/ui/`.
3. **PR 4.3 — sweep feature pages.** Auth, overview, clients, exercises,
   workouts.
4. **PR 4.4 — charts + edge cases.** Recharts theming helper, image overlays,
   any remaining stragglers; enable the lint rule.

## Risks & open questions

- Recharts requires colors as props — needs a small `useChartColors()` hook
  reading `getComputedStyle(document.documentElement)`.
- Brand assets (logos) may need a dark variant. Coordinate with
  `BRANDING_ARCHITECTURE.md`.
- Some toast colors come from the toast library; confirm theming hooks.
