# BookAnything Backend

Backend API for **BookAnything**: booking pages for businesses, customer
bookings, payments, notifications, an AI booking agent, ML no-show and demand
models, travel orders, a public API and an MCP server.

The full backend is written in **Python** with **FastAPI**. This repository is
backend only: it serves JSON, plus the allowed API reference page at
`/api/docs`. The frontend is a separate app that will use `docs/openapi.yaml`
and `docs/FRONTEND_HANDOFF.md`.

**Current status: Phase 0 complete (Python/FastAPI rebuild) — waiting at the
gate for owner confirmation.**
Only the foundation and system endpoints exist so far. No business endpoint is
pretending to work before its phase.

## 1. What works right now

| Endpoint                | Purpose                                                           |
| ----------------------- | ----------------------------------------------------------------- |
| `GET /api/health`       | Liveness check. No database call.                                 |
| `GET /api/health/ready` | Readiness check. Calls PostgreSQL and returns 503 if unavailable. |
| `GET /api/docs`         | Scalar API reference (loads Scalar from jsDelivr).                |
| `GET /api/docs/openapi` | Generated OpenAPI 3.1 YAML (served from `docs/openapi.yaml`).     |
| Any unknown path        | JSON 404 envelope, never an HTML error page.                      |

Every API response has an `X-Request-Id`, security headers (HSTS, nosniff,
no-referrer, frame deny, Permissions-Policy), `Cache-Control: no-store`, and
uses the response envelope (`data` + `meta` on success, `error` on failure).

## 2. Requirements

- **Python 3.11+**. Built and tested on Python 3.13.2.
- **PostgreSQL 15+** for real database tests. Either:
  - local PostgreSQL on `127.0.0.1:54329` with user `postgres`, password
    `bookanything_test` and database `bookanything_test`, or
  - Docker Desktop running (the reset script starts `postgres:15-alpine`), or
  - any PostgreSQL set through `TEST_DATABASE_URL`.

No Node.js or npm is required.

| File                        | Packages                                                   |
| --------------------------- | ---------------------------------------------------------- |
| `requirements.txt`          | Runtime: FastAPI, Uvicorn, Pydantic, psycopg, PyYAML       |
| `requirements-dev.txt`      | Runtime + pytest, ruff, mypy, pip-audit, httpx             |
| `requirements-ml.txt`       | Later ML/data work: pandas, scikit-learn, ONNX, embeddings |
| `scripts/report/requirements.txt` | PDF report generator only                           |

## 3. Quick start (PowerShell)

```powershell
# 1. Install runtime and development packages
python -m pip install -r requirements-dev.txt

# 2. Create your local environment file (never commit it)
Copy-Item .env.example .env.local

# 3. Create the disposable test database from scratch
python scripts/db/reset_test_db.py

# 4. Generate docs/openapi.yaml from the FastAPI app
python scripts/openapi/generate.py

# 5. Start the API on http://localhost:3001
python run.py --reload
```

In a second terminal:

```powershell
curl.exe http://localhost:3001/api/health
curl.exe http://localhost:3001/api/health/ready
Invoke-RestMethod http://localhost:3001/api/health | ConvertTo-Json -Depth 5
```

Open `http://localhost:3001/api/docs` in a browser for the Scalar reference.

## 4. Test database

`python scripts/db/reset_test_db.py` never touches `DATABASE_URL`. It only
resets the test database:

1. Finds PostgreSQL in this order: `TEST_DATABASE_URL`, local PostgreSQL
   `127.0.0.1:54329`, then Docker.
2. Drops and recreates the test database.
3. Applies `scripts/db/bootstrap.sql` (roles, auth/storage stubs, extensions,
   migration table).
4. Applies every `supabase/migrations/*.sql` in filename order and records it
   in `supabase_migrations.schema_migrations`.

Override the target when needed:

```powershell
$env:TEST_DATABASE_URL = "postgresql://postgres:bookanything_test@127.0.0.1:54329/bookanything_test"
python scripts/db/reset_test_db.py
```

## 5. Quality gates

```powershell
python -m ruff check .                  # Lint
python -m ruff format --check .         # Formatting
python -m mypy                          # Static type check
python scripts/openapi/generate.py --check   # OpenAPI drift check
python scripts/db/reset_test_db.py      # Real PostgreSQL, from empty
python -m pytest                        # Unit + database tests
python -m pip_audit -r requirements.txt # Dependency audit
```

`python -m pytest -m "not db"` runs the unit tests without PostgreSQL.
`python -m pytest -m db` runs only the real database tests.

Current result: **39 tests pass** (32 unit tests + 7 PostgreSQL tests),
ruff and mypy pass, OpenAPI is up to date, and pip-audit reports 0 known
vulnerabilities in runtime dependencies. GitHub Actions runs the same checks.

## 6. Reports

```powershell
python -m pip install -r scripts/report/requirements.txt
python scripts/report/make_pdf.py --input docs/reports/src/phase-00-setup.json --output docs/reports/phase-00-setup.pdf --openapi docs/openapi.yaml
```

## 7. Project layout

```text
app/                        FastAPI application
  main.py                   App factory, exception handlers, JSON 404 fallback
  config.py                 Settings from environment and .env.local
  schemas.py                Pydantic models shared with OpenAPI
  responses.py              Envelope builders and security headers
  errors.py                 Stable error codes and AppError
  middleware.py             Request IDs, baseline headers, generic 500
  db.py                     Readiness database check
  dependencies.py           Small shared FastAPI dependencies
  api/health.py             GET /api/health, GET /api/health/ready
  api/docs.py               GET /api/docs, GET /api/docs/openapi
run.py                      Starts Uvicorn on PORT from settings (default 3001)

scripts/db/                 bootstrap.sql and reset_test_db.py
scripts/openapi/            generate.py (writes docs/openapi.yaml)
scripts/report/             Reusable reportlab PDF generator
supabase/migrations/        SQL migrations (none yet; Phase 1 starts them)
tests/                      pytest unit and database tests
docs/                       OpenAPI spec, decisions, questions, security, handoff
data/, ml/, models/         Placeholders for later data and ML phases
```

## 8. Documentation

- `docs/openapi.yaml` — generated API contract (OpenAPI 3.1).
- `docs/FRONTEND_HANDOFF.md` — base URL, envelope, errors and request IDs.
- `docs/DECISIONS.md` — owner answers and decision log (D-010 records the
  Python/FastAPI rebuild).
- `docs/QUESTIONS.md` — open questions for the owner.
- `docs/SECURITY.md` — threat model and truthful E1–E32 status.
- `docs/data/DATA_AUDIT.md` — missing owner data files and cleaning rules.
- `docs/reports/phase-00-setup.pdf` — Phase 0 report.

## 9. What Phase 0 includes

- Built: FastAPI project foundation, strict Pydantic schemas, ruff, mypy,
  pytest, CI workflow, real PostgreSQL test database bootstrap and reset,
  health/readiness/docs endpoints, response envelope, safe error handling,
  request IDs, security headers, OpenAPI generation and the Phase 0 PDF report.
- Not built yet: business migrations, auth, RLS policies, bookings, payments,
  notifications, AI, ML and travel features. Each arrives in its own phase.
