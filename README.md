# BookAnything Backend

Backend API for **BookAnything**: booking pages for businesses, customer
bookings, payments, notifications, AI booking agent, ML no-show and demand
models, travel orders, public API and an MCP server.

This repository is **backend only**. The only HTML it serves is the API
reference at `/api/docs`. The frontend will be built later from
`docs/openapi.yaml`, `docs/api-types.d.ts` and `docs/FRONTEND_HANDOFF.md`.

**Current status: Phase 0 complete — waiting at the gate for owner confirmation.**
Only the foundation and system endpoints exist so far. No business endpoint is
pretending to work before its phase.

## 1. What works right now

| Endpoint                | Purpose                                                           |
| ----------------------- | ----------------------------------------------------------------- |
| `GET /api/health`       | Liveness check. No database call.                                 |
| `GET /api/health/ready` | Readiness check. Calls PostgreSQL and returns 503 if unavailable. |
| `GET /api/docs`         | Scalar API reference (loads Scalar from jsDelivr).                |
| `GET /api/docs/openapi` | Generated OpenAPI 3.1 YAML (served from `docs/openapi.yaml`).     |
| Any unknown `/api/*`    | JSON 404 envelope, never an HTML error page.                      |

Every API response has an `X-Request-Id`, security headers (HSTS, nosniff,
no-referrer, frame deny, Permissions-Policy), `Cache-Control: no-store`, and
uses the response envelope from the brief.

## 2. Requirements

- **Node.js 22 LTS** (`.nvmrc`). This build machine had Node 24.16.0, so
  `engines` allows `>=22 <25`; CI runs Node 22.
- **PostgreSQL 15+** for real database tests. Either:
  - Docker Desktop running (the test script starts `postgres:15-alpine` on port
    54329), **or**
  - a local PostgreSQL 15+ listening on port 54329 with user `postgres` and
    password `bookanything_test` (the disposable test password), **or**
  - any PostgreSQL 15+ instance via `TEST_DATABASE_URL`.
- **Python 3.11+** only for reports and later ML/data scripts.
- Python packages: `pip install -r requirements.txt` (report-only subset:
  `pip install -r scripts/report/requirements.txt`).

## 3. Setup in about 10 minutes

```powershell
# 1. Enter the project and install Node dependencies
npm ci

# 2. Create your local environment file (never commit it)
Copy-Item .env.example .env.local
#    For the quick local start, the default DATABASE_URL points at the local
#    test database. Replace the Supabase/Stripe/etc. placeholders later.

# 3. Create/reset the disposable test database and apply the Supabase-like stub
npm run db:test:reset

# 4. Generate docs/openapi.yaml and docs/api-types.d.ts from the zod schemas
npm run openapi:generate

# 5. Start the API on http://localhost:3001
npm run dev
```

In a second terminal:

```powershell
curl.exe http://localhost:3001/api/health
curl.exe http://localhost:3001/api/health/ready
curl.exe http://localhost:3001/api/v1/does-not-exist
```

Open the API reference at <http://localhost:3001/api/docs>.

### What `npm run db:test:reset` does

1. Uses `TEST_DATABASE_URL` if set.
2. Otherwise tries local PostgreSQL at `127.0.0.1:54329`.
3. Otherwise starts/reuses Docker container `bookanything-test-db`
   (`postgres:15-alpine`, port 54329, disposable password `bookanything_test`).
4. Drops and recreates the `bookanything_test` database, applies
   `scripts/db/bootstrap.sql`, then applies every
   `supabase/migrations/*.sql` in filename order.

The bootstrap creates roles `anon`, `authenticated`, `service_role`, the `auth`
schema (`auth.users`, `auth.uid()`, `auth.role()`, `auth.jwt()`), a `storage`
stub and the required extensions (`pgcrypto`, `btree_gist`, `pg_trgm`; `vector`
only if available). It never touches `DATABASE_URL` or a real Supabase project.

## 4. Test and quality commands

```powershell
npm run lint             # ESLint
npm run typecheck        # TypeScript strict
npm run openapi:check    # Fails if docs/openapi.yaml or api-types.d.ts is stale
npm run db:test:reset    # Real PostgreSQL, from empty
npm test                 # Unit + database tests (Vitest)
npm run build            # Next.js production build
npm audit --audit-level=high
```

`npm run test:unit` runs without a database. `npm test` includes the real
PostgreSQL tests, so run `npm run db:test:reset` first.

Phase 0 result: **37 tests passed, 0 failed, 0 skipped** (see
`docs/reports/phase-00-setup.pdf`).

## 5. PDF reports

Reports are generated from JSON with `scripts/report/make_pdf.py` (reportlab,
DejaVu Sans). Endpoint tables come from `docs/openapi.yaml`.

```powershell
pip install -r scripts/report/requirements.txt
npm run report:pdf
```

`npm run report:pdf` rebuilds the Phase 0 report. To build a report from a
different JSON source, call the generator directly:

```powershell
python scripts/report/make_pdf.py --input docs/reports/src/<source>.json --output docs/reports/<name>.pdf --openapi docs/openapi.yaml
```

DejaVu fonts are read from matplotlib's bundled fonts. To use local copies
instead, put `DejaVuSans.ttf` and its bold/italic variants in
`scripts/report/assets/fonts/` (git-ignored).

## 6. Project layout

```
app/api/                      Next.js route handlers only (no pages)
  health/                     liveness + readiness
  docs/                       API reference HTML + OpenAPI YAML
  [...notFound]/              JSON 404 for unknown /api/* paths
lib/http/                     envelope, errors, headers, route wrapper, OpenAPI registry
lib/db/                       postgres (porsager) client with bigint-as-number
scripts/db/                   test database bootstrap + reset script
scripts/openapi/              OpenAPI + TypeScript type generator
scripts/report/               reusable PDF report generator
tests/unit/                   unit tests
tests/db/                     real PostgreSQL tests
supabase/migrations/          SQL migrations (first migration arrives in Phase 1)
supabase/seed/                labelled demo seeds (later phases)
docs/                         decisions, questions, security, data audit, reports, OpenAPI
.github/workflows/ci.yml      lint, typecheck, OpenAPI check, DB tests, build, audit, secret scan
```

Planned folders from the brief (`lib/core`, `lib/engine`, `lib/providers`,
`lib/payments`, `lib/ai`, `lib/ml`, `lib/security`, `lib/notifications`, `ml/`,
`models/`, `scripts/data/`, `tests/security`, `tests/api`, `tests/load`) are
added in the phase that first needs them. Nothing empty is created just to look
complete.

## 7. How this build is kept honest

- Real data, synthetic data and demo data are always labelled separately.
- No test result or metric is written by hand; numbers in reports come from
  actual command output.
- No production secret is in the repository. `.env.local` and `.env` are
  git-ignored; `.env.example` has placeholders only.
- No business feature is marked done before its phase, its tests and its report.
- Code style is intentionally simple and explicit ("fresher portfolio" style):
  small files, plain functions and comments only where the reason is not obvious.

## 8. Phase 0 status and limitations

- Built: project setup, strict TypeScript, lint/format, CI workflow,
  Supabase-like PostgreSQL test database, health/readiness, JSON envelope,
  error handling, request IDs, OpenAPI generation, TypeScript API types, data
  audit (files missing), PDF report generator, Phase 0 PDF report, decisions,
  questions, initial threat model.
- **Not tested / not available:**
  - Real Supabase Auth, Storage and Realtime (no project credentials in the
    environment; local harness only).
  - Live Stripe and Razorpay sandbox calls (keys not in the environment).
  - Supplier sandboxes (owner has none; mock adapter comes in Phase 13).
  - `pgvector` on the local test PostgreSQL (not installed; needed in Phase 11).
  - Owner notebooks and datasets (missing from the workspace; see
    `docs/data/DATA_AUDIT.md`).
  - GitHub Actions has not run yet because the folder was not a pushed GitHub
    repository at the time of writing.
  - Docker fallback of the test reset script was not exercised on this machine
    because Docker Desktop is not running; local PostgreSQL 15.20 and the
    explicit `TEST_DATABASE_URL`-style connection were tested.
- Open questions: `docs/QUESTIONS.md`. Decisions: `docs/DECISIONS.md`.
- Next step: wait for the owner's "continue" before Phase 1 (database
  foundation, RLS, auth, security baseline).
