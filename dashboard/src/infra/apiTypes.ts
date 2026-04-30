/**
 * Typed helpers around the generated OpenAPI schema.
 *
 * The runtime client is still axios (`./api`). These helpers exist so feature
 * folders can import path/operation types from a single place and wrap call
 * sites incrementally. New endpoints added by platform-v2 #1, #2, #3 should
 * use this module instead of hand-written `types.ts` files.
 *
 * See `docs/platform-v2/05-openapi-typegen.md`.
 */
import type { paths, components } from './api-schema'

export type ApiPaths = paths
export type ApiSchemas = components['schemas']

/**
 * `ResponseEnvelopeMiddleware` wraps every JSON response in `{success, data, meta}`
 * unless the payload already declares its own `success` key
 * (see `api/app/core/middleware.py`). Generated OpenAPI types describe the
 * inner `data` shape, so wrap them at the call site with this helper.
 */
export interface Envelope<T> {
  success: boolean
  data: T
  meta?: {
    requestId?: string
    timestamp?: string
    processTime?: string
    [key: string]: unknown
  }
}
