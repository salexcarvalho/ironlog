# #5 — OpenAPI → TypeScript type generation

## Goal

Eliminate the parallel hand-maintained type definitions in
`dashboard/src/**/types.ts` by generating TypeScript types directly from the
FastAPI OpenAPI schema. Every new endpoint added by issues #1, #2 and #3
must land with auto-generated types, not hand-rolled ones.

## Scope

**In:**
- `openapi-typescript` added as a dev dependency in `dashboard/`.
- `npm run typegen` script that fetches the schema (from a running API or a
  committed `openapi.json`) and emits `dashboard/src/infra/api-schema.d.ts`.
- A typed wrapper (`apiClient<paths>`) replacing the current ad-hoc axios
  call sites for at least one router as proof-of-concept.
- CI job that fails if the committed `openapi.json` snapshot differs from
  what the API currently emits (prevents drift).
- API exposes `/openapi.json` in production (currently only in dev via
  FastAPI default). Confirm `app.openapi_url` is set and not gated on
  `DEBUG`.

**Out:**
- Migrating every existing call site. Do that incrementally as files are
  touched by other work.
- Generating clients (just types — keep axios as the runtime).

## Dependencies

None. This is the first issue to ship.

## Acceptance criteria

- [ ] `npm run typegen` regenerates `api-schema.d.ts` from `openapi.json`.
- [ ] CI step `typegen:check` runs `npm run typegen` and `git diff --exit-code`.
- [ ] At least one feature module (suggest `auth`) imports types from
      `api-schema.d.ts` instead of a hand-written `types.ts`.
- [ ] The API responds with a valid OpenAPI 3.x document at `/openapi.json`
      in all environments.
- [ ] CONTRIBUTING.md gains a short "Updating API types" section.

## PR breakdown

1. **PR 5.1 — typegen pipeline.** Add dependency, npm script, committed
   `dashboard/openapi.json` snapshot, generated `api-schema.d.ts`, CI check.
2. **PR 5.2 — first consumer.** Convert `dashboard/src/features/auth/**` to
   use the generated types. Document the pattern.

## Risks & open questions

- The `ResponseEnvelopeMiddleware` wraps payloads in `{success, data, meta}`.
  Generated types describe the inner `data` shape — wrap them in
  `Envelope<T>` at the call site (the wrapper type can live next to
  `apiClient`).
- Some endpoints currently return `Any` on the Pydantic side. Tightening
  those to concrete models is a prerequisite for useful generated types and
  may surface alongside this issue.
