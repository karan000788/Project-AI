# Frontend handoff

Last updated: 2026-12-29 (Phase 0)

This document grows every phase. It is written for the frontend developer who
will build the animated UI **without reading backend code**. Phase 0 covers
only the base URL, response format, request IDs and system endpoints. Full
authentication, booking, payment, realtime/SSE, upload, AI and travel flows
are added in the phase that implements them.

## 1. Base URL and content type

- Local backend: `http://localhost:3001` (`python run.py --reload`).
- Local frontend origin allowed by CORS: `http://localhost:3000`.
- Requests and responses are JSON (`Content-Type: application/json`), except
  `GET /api/docs` (HTML) and `GET /api/docs/openapi` (YAML).
- Business endpoints will live under `/api/v1`. Phase 0 system endpoints are
  outside the version prefix: `/api/health`, `/api/health/ready`,
  `/api/docs`, `/api/docs/openapi`.
- Machine-readable contract:
  - `docs/openapi.yaml` (OpenAPI 3.1, generated from the same Pydantic models
    used at runtime)
  - live UI: `GET /api/docs`
  - optional TypeScript types for the frontend, generated in the frontend
    repo from the OpenAPI file:
    `npx openapi-typescript docs/openapi.yaml -o src/types/api.d.ts`

## 2. Response envelope (stable)

Every JSON response is one of these two shapes. No endpoint returns a bare
object.

### Success

```json
{
  "data": { "...": "endpoint-specific payload" },
  "meta": {
    "request_id": "b33d2ef3-5623-4f10-aa67-261bfd77111a"
  }
}
```

`meta` may also carry `page`, `page_size`, `total` and `server_time` from the
phase that introduces lists or deadlines.

### Error

```json
{
  "error": {
    "code": "NOT_FOUND",
    "message": "The requested endpoint was not found.",
    "details": null,
    "request_id": "0d78ad9b-2fe8-491f-bf79-8b8a2cb95935"
  }
}
```

- Switch on `error.code`, never on `error.message`. Messages are English.
- `error.details` is `null`, an object, or an array. For `VALIDATION` it has
  `{ "issues": [{ "path": ["field"], "code": "...", "message": "..." }] }`.
- `error.request_id` is always the same as the `X-Request-Id` response header.
  Show it in support/error screens.

Stable error codes at the end of Phase 0:

`VALIDATION, UNAUTHENTICATED, FORBIDDEN, NOT_FOUND, CONFLICT, SLOT_UNAVAILABLE,
HOLD_EXPIRED, INVALID_TRANSITION, POLICY_VIOLATION, RATE_LIMITED, PAYMENT_ERROR,
NOT_CONFIGURED, INTERNAL`

HTTP status mapping: `VALIDATION` 400, `UNAUTHENTICATED` 401, `PAYMENT_ERROR`
402, `FORBIDDEN` 403, `NOT_FOUND` 404, `CONFLICT`/`SLOT_UNAVAILABLE`/
`INVALID_TRANSITION` 409, `HOLD_EXPIRED` 410, `POLICY_VIOLATION` 422,
`RATE_LIMITED` 429, `INTERNAL` 500, `NOT_CONFIGURED` 503.

Suggested UI behaviour for Phase 0 codes:

| Code                           | Suggested UI behaviour                                                              |
| ------------------------------ | ----------------------------------------------------------------------------------- |
| `VALIDATION`                   | Highlight fields from `details.issues[].path`; show messages inline                 |
| `NOT_FOUND`                    | Show empty/not-found state, not a crash                                             |
| `NOT_CONFIGURED` or `INTERNAL` | Friendly error state with retry and the request ID                                  |
| Anything else                  | Generic error toast using the translated code; full mapping arrives with each phase |

## 3. Headers on every API response

- `X-Request-Id`: server-generated UUID; also in `meta.request_id` or
  `error.request_id`.
- `Cache-Control: no-store`.
- `Content-Type: application/json; charset=utf-8` for JSON.
- `Strict-Transport-Security`, `X-Content-Type-Options: nosniff`,
  `Referrer-Policy: no-referrer`, `X-Frame-Options: DENY`,
  `Permissions-Policy: camera=(), microphone=(), geolocation=()`.

## 4. Phase 0 endpoints

### `GET /api/health` — liveness

Does not touch the database. Safe for frequent polling.

```json
{
  "data": {
    "status": "ok",
    "service": "bookanything-backend",
    "version": "0.1.0",
    "environment": "development",
    "timestamp": "2026-12-29T05:51:09.373Z",
    "uptime_seconds": 6
  },
  "meta": {
    "request_id": "b33d2ef3-5623-4f10-aa67-261bfd77111a"
  }
}
```

### `GET /api/health/ready` — readiness (includes PostgreSQL)

Success (`200`):

```json
{
  "data": {
    "status": "ready",
    "checks": { "database": "ok" },
    "database_latency_ms": 12,
    "timestamp": "2026-12-29T05:51:09.601Z"
  },
  "meta": { "request_id": "79f57763-3b43-48f3-9f0f-c775b7d6c905" }
}
```

Failure (`503`):

```json
{
  "error": {
    "code": "NOT_CONFIGURED",
    "message": "The service is not ready.",
    "details": { "checks": { "database": "unavailable" } },
    "request_id": "79f57763-3b43-48f3-9f0f-c775b7d6c905"
  }
}
```

The frontend usually does not need readiness. It is for deployment monitors.

### Unknown `/api/*`

Returns HTTP 404 with the error envelope and `code: "NOT_FOUND"`.

## 5. API reference UI

- Human UI: `GET /api/docs`
- Raw spec: `GET /api/docs/openapi`
- Local file: `docs/openapi.yaml`

## 6. Coming in later phases (not built yet)

- Auth transport: cookies for the same-site browser frontend and Bearer for
  other clients (G4).
- Booking status enum: `draft, pending_payment, confirmed, checked_in,
completed, cancelled, no_show, expired, failed, refunded`.
- Booking SSE event names: `status_changed, hold_tick, payment_update, done`.
- AI chat SSE events: `message_start, token, tool_call, tool_result,
confirmation_required, message_end, error`.
- Travel progress SSE events: `step_started, step_succeeded, step_failed, done`.
- Upload signed URL flow, payment redirect flow, hold → checkout → pay →
  confirmed sequence, AI draft → explicit confirmation sequence, full error
  handling table and Postman/Bruno collection.

Nothing in section 6 exists yet; it is listed so frontend planning can start
from the stable names in the brief.
