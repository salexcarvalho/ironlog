# #6 — Mobile / responsive layout

## Goal

Make the dashboard fully usable on phones (≥360 px) and tablets without
horizontal scroll or hidden controls. Replace the fixed sidebar with a
drawer on small viewports and reflow tables / charts.

## Scope

**In:**
- New `Layout` shell that switches between sidebar (≥`lg`) and a slide-in
  drawer (`< lg`), with a hamburger button in the topbar.
- A responsive table primitive in `shared/ui/` that becomes a
  vertical card list below `md`. Adopted by clients/workouts/exercises lists.
- Charts wrapped in `<ResponsiveContainer>` and given mobile-friendly
  defaults (smaller fonts, fewer ticks).
- Form layouts (auth, client edit, workout editor) audited for
  one-column-on-mobile.
- Touch targets ≥44 px; primary actions reachable with one thumb.
- Viewport meta verified in `index.html`.

**Out:**
- Native iOS/Android apps. The mobile app already lives in `app/`.
- Pixel-perfect parity with desktop — a few advanced screens (e.g. heavy
  analytics tables) may render a "use desktop" note for now (must be
  flagged in the issue).

## Dependencies

- **Blocks on #4 (theming)** so the sweep edits each component once with
  semantic tokens already in place.
- **Blocks on #7 (i18n)** so strings are already extracted and the sweep
  doesn't conflict with translation refactors.

## Acceptance criteria

- [ ] No horizontal scroll on iPhone SE (375 px) for the routes listed in
      the acceptance test plan.
- [ ] Sidebar drawer opens, traps focus, closes on ESC and on backdrop tap.
- [ ] Tables collapse into card list under `md`; sortable columns become a
      dropdown.
- [ ] Lighthouse Mobile score ≥ 90 on `/login` and `/overview`.
- [ ] Visual regression suite (Playwright trace screenshots) covers the key
      mobile breakpoints.

## PR breakdown

1. **PR 6.1 — Layout shell + drawer + topbar.** Just the chrome.
2. **PR 6.2 — Responsive table primitive.** Build it; convert `clients`
   list as the first consumer.
3. **PR 6.3 — Auth + onboarding screens.** Forms one-column on mobile.
4. **PR 6.4 — Workouts / exercises / overview.** Charts and editors.
5. **PR 6.5 — Polish + lighthouse + visual regressions.**

## Risks & open questions

- Some Recharts components don't shrink gracefully — may need a `BarChart`
  → `AreaChart` swap on mobile or a "tap a bar to see details" pattern.
- Drag-and-drop in the workout editor needs a touch-friendly fallback;
  scope the minimum viable interaction.
