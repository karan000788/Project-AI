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

## D-010 — Backend rewritten in Python with FastAPI (2026-12-29)

After the Phase 0 report the owner asked for the full backend in Python and
chose FastAPI with a full replacement of the Next.js/TypeScript code. The
Phase 0 scope, API paths, envelope, error codes, request IDs, security
headers, port 3001 and OpenAPI contract are unchanged. The Next.js/TypeScript
Phase 0 files are kept only in git history.

- **Runtime:** Python 3.11+ (tested on 3.13.2), FastAPI 0.136.3, Uvicorn
  0.49.0, Pydantic 2.13.4, pydantic-settings 2.15.0, psycopg 3.3.10 and
  PyYAML 6.0.3. No Node.js or npm is needed for the backend.
- **Structure:** `app/main.py` builds the app; `app/api/health.py` and
  `app/api/docs.py` hold the routes; `app/responses.py`, `app/errors.py`,
  `app/schemas.py` and `app/middleware.py` hold the shared HTTP contract;
  `app/db.py` holds the readiness check; `run.py` starts Uvicorn.
- **Database access:** readiness runs one short-lived synchronous psycopg
  connection in a worker thread with a 2 second timeout. The sync driver is
  used because psycopg async mode does not support the default Windows
  Proactor event loop. A connection pool arrives with the Phase 1 data layer.
- **Test database:** `scripts/db/reset_test_db.py` replaces the TypeScript
  reset script. The order is still `TEST_DATABASE_URL`, then local PostgreSQL
  on port 54329, then Docker.
- **Validation and errors:** Pydantic v2 models with `extra="forbid"` replace
  zod. FastAPI validation errors are converted to 400 `VALIDATION` issues
  with only `path`, `code` and `message` (raw input is not echoed).
- **OpenAPI:** FastAPI generates the document from the same Pydantic models
  used at runtime. `scripts/openapi/generate.py` writes `docs/openapi.yaml`
  and has a `--check` mode for CI. `docs/api-types.d.ts` was removed; the
  frontend can generate TypeScript types from `docs/openapi.yaml` with
  `npx openapi-typescript docs/openapi.yaml -o src/types/api.d.ts`.
- **Tooling:** pytest 9.2.0, ruff 0.17.8, mypy 2.5.0 and pip-audit 2.10.0.
  Dependencies are split into `requirements.txt` (runtime),
  `requirements-dev.txt` (tests, lint, types, audit), `requirements-ml.txt`
  (later data/ML work) and `scripts/report/requirements.txt` (PDF report).
- **Reports:** the PDF report is rebuilt with
  `python scripts/report/make_pdf.py ...`; the `npm run report:pdf` shortcut
  no longer exists.

This supersedes D-001 (Node.js), the Next.js parts of D-002 to D-007 and the
zod/Python-package wording in D-009. D-003 (`INTERNAL`, Q-002), D-004
(readiness 503 details), D-005 (optional pgvector), D-006 (port 3001) and
D-008 (safe error logs) still apply.
