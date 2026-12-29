# Decisions log

Newest entries are appended at the bottom. Each entry records the date, the
choice, and why it was made. If the owner disagrees, add a new entry rather
than editing history.

## Owner answers before Phase 0 (2026-12-29)

| #   | Question                      | Owner answer                             | Effect on the build                                                                                                                                                                                                             |
| --- | ----------------------------- | ---------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| O1  | LLM provider and key          | **Gemini only**                          | Gemini is the default provider in the wrapper. Claude support stays optional behind the same interface. No key is stored in the repo.                                                                                           |
| O2  | Email sender                  | **Resend test sender**                   | `EMAIL_FROM` defaults to Resend's onboarding sender until a domain is verified.                                                                                                                                                 |
| O3  | Stripe and Razorpay test keys | **Both ready**                           | Provider interfaces and offline signature tests will be built. Keys were not placed in the environment, so live sandbox calls stay untested until the owner adds them to `.env.local`.                                          |
| O4  | Supabase project              | **Project exists** (region not supplied) | Migrations and local tests use a Supabase-like PostgreSQL database. Supabase credentials are still needed in `.env.local` for Auth/Storage/Realtime integration tests.                                                          |
| O5  | Supplier sandbox accounts     | **None**                                 | Mock travel adapter first. Real Amadeus/Duffel adapters will be written and clearly marked untested.                                                                                                                            |
| O6  | Demo cities                   | **Chosen by the builder**                | **London, New York, Bengaluru.** They have good OpenStreetMap coverage and cover GMT/BST, America/New_York DST and Asia/Kolkata (+05:30). DST unit tests still cover Paris, New York, Sydney, Kolkata and Kathmandu explicitly. |
| O7  | Frontend origins              | **http://localhost:3000**                | CORS allowlist comes from `FRONTEND_ORIGINS`; no wildcard with credentials.                                                                                                                                                     |
| O8  | FAQ LLM calls                 | **Allowed, maximum 100 calls**           | The FAQ-from-reviews script will enforce `FAQ_LLM_MAX_CALLS=100` and record actual usage.                                                                                                                                       |
| O9  | Proposed G10 items            | **None approved**                        | No blurhash, availability/days, geocoding proxy or text-to-speech endpoint. They stay in `QUESTIONS.md`.                                                                                                                        |
| O10 | "Built by a fresher" style    | **Simple, readable, portfolio-style**    | Straightforward files, explicit code, small functions, comments only where the reason is not obvious. No clever abstractions or unnecessary libraries.                                                                          |

## D-001 — Node.js version on this machine (2026-12-29)

The target runtime is Node.js 22 LTS (`.nvmrc` = `22`, CI uses Node 22).
This development machine has Node.js 24.16.0 and no Node 22 installed.
`engines` therefore allows `>=22 <25`. Phase 0 was built and tested on Node
24.16.0. CI is the check that runs on Node 22.

## D-002 — Local PostgreSQL for tests (2026-12-29)

Docker Desktop is not running on this machine (only the `docker` CLI exists).
PostgreSQL 15.20 was installed locally as the Windows service
`postgresql-bookanything` on port `54329` with the disposable test password
`bookanything_test`.

`scripts/db/reset-test-db.ts` resolves the test server in this order:

1. `TEST_DATABASE_URL` if set (used by CI),
2. PostgreSQL on `127.0.0.1:54329` with the test password,
3. Docker container `bookanything-test-db` (image `postgres:15-alpine`).

The password is for the disposable test database only and is not a production
secret.

## D-003 — Error code for unexpected failures (2026-12-29)

The G1 error-code list has no code for HTTP 500. The backend uses `INTERNAL`
(HTTP 500) and documents it in OpenAPI and `docs/api-types.d.ts`. The missing
code is raised in `QUESTIONS.md`; no other new codes were added.

## D-004 — Readiness failure code (2026-12-29)

`GET /api/health/ready` returns HTTP 503 with code `NOT_CONFIGURED` for any
failed dependency check, with details `{ "checks": { "database": "unavailable" } }`.
The driver error is never returned or logged with its message, because it may
contain connection details. A generic readiness error avoids adding another
undocumented error code.

## D-005 — pgvector is not installed locally (2026-12-29)

The local PostgreSQL 15 server does not have `pgvector` available. The test
bootstrap enables `vector` only when the extension is available. Phase 0 does
not need it. Before Phase 11 (semantic search and RAG), vector migrations need
either a pgvector-enabled PostgreSQL or the Supabase project. Recorded as an
open question.

## D-006 — Backend dev port (2026-12-29)

The backend runs on port `3001` by default (`npm run dev`, `npm start`) so it
does not collide with the future frontend at `http://localhost:3000`, which is
the default CORS origin. `APP_URL` in `.env.example` is
`http://localhost:3001`.

## D-007 — API docs are the only HTML (2026-12-29)

`GET /api/docs` serves a small HTML shell that loads Scalar from jsDelivr and
points it at `GET /api/docs/openapi`. The OpenAPI YAML is generated from the
same zod schemas used by the routes. No other HTML or UI is built.

## D-008 — Error logging never stores exception messages (2026-12-29)

For unexpected errors the route wrapper logs only `event`, `request_id` and
`error_name`. Exception messages from database drivers or HTTP clients may
contain connection strings, SQL fragments or user data, so they are not
logged. This follows E21 even though full log redaction tools arrive with the
security baseline.

## D-009 — Python versions on this machine (2026-12-29)

The spec asks for Python 3.11+. This machine has Python 3.13.2. All listed ML
and reporting packages installed successfully on 3.13.2. `reportlab` was
pinned to 4.5.1 with Pillow 11.3.0 so the report generator works without
breaking other tools already installed in the global Python environment.
Python package pins live in `requirements.txt` and
`scripts/report/requirements.txt`.
