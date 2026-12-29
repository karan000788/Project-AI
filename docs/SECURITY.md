# Security blueprint and status

Last updated: 2026-12-29 (end of Phase 0)

This file is a living document. It records the threat model and the truthful
status of every security requirement (E1–E32). A row is marked **Done** only
when the control is implemented **and** has an automated test that passed.

## 1. What we are protecting

| Asset                                                              | Why it matters                                                                  |
| ------------------------------------------------------------------ | ------------------------------------------------------------------------------- |
| Customer personal data (name, email, phone, booking history)       | Privacy; account takeover and spam risk                                         |
| Traveller/passport data                                            | Highest sensitivity; encrypted at application level and deleted after retention |
| Payments, refunds and payouts                                      | Direct financial loss, duplicate refunds, fraud                                 |
| Business data (services, prices, availability, customers, revenue) | Owners must never see each other's data                                         |
| Accounts and roles (`customer`, `owner`, `staff`, `admin`)         | Admin and owner actions are high privilege                                      |
| API keys, webhooks, cron secret                                    | Can create bookings, read data or trigger jobs                                  |
| AI agent and token budgets                                         | Prompt injection, data exfiltration, cost abuse                                 |
| Audit log                                                          | Must be append-only and trustworthy for investigations                          |

## 2. Threat model (initial — expanded in Phase 1 and Phase 15)

| #   | Attacker / attack path              | Example                                                               | Mitigation                                                                                                                                             |
| --- | ----------------------------------- | --------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ |
| T1  | Anonymous internet user probes IDs  | Guessing `/bookings/{id}` or `/businesses/{id}`                       | RLS plus code checks; missing and forbidden resources both return 404; UUIDs; tests for IDOR                                                           |
| T2  | Malicious authenticated customer    | Tries to reach owner/admin endpoints or change own role               | Role column grants; `profiles.role` not writable by clients; RBAC tests                                                                                |
| T3  | Rival owner                         | Reads or changes another owner's business, bookings, customers        | Ownership checks in core and RLS policies tested as `anon` and `authenticated`                                                                         |
| T4  | Credential stuffing / brute force   | Many logins against one email or from one IP                          | Per-IP and per-account rate limits, progressive delay, generic errors, logs                                                                            |
| T5  | Session theft via XSS/CSRF          | Cookie stolen or state-changing request forged                        | HttpOnly/Secure/SameSite=Lax cookies, Origin checks, JSON content type, CORS allowlist                                                                 |
| T6  | Malformed or oversized input        | Huge JSON body, unknown fields, injection strings                     | Pydantic strict models, body size limits, parameterised SQL only                                                                                       |
| T7  | SQL injection                       | Injecting through filters, sort or search                             | No string concatenation of user values; fixed sort columns; parameterised queries; analytics tools are predefined functions                            |
| T8  | Server-side request forgery (SSRF)  | Owner supplies a URL for import                                       | Phase 4/6 fetch helper: https only, block private/link-local ranges, DNS check, timeout and size limit; supplier URLs fixed in config                  |
| T9  | Upload abuse                        | HTML/script uploaded as an image; huge file                           | Magic-byte check, allowlist JPEG/PNG/WebP, 5 MB limit, random names, business folder, no HTML serving                                                  |
| T10 | Webhook forgery or replay           | Fake "payment succeeded" call                                         | Signature verification on raw body, constant-time compare, timestamp check, idempotent event storage                                                   |
| T11 | Duplicate/late payment              | Two clicks, or payment after hold expiry                              | Server recomputes prices; idempotency keys; refunds reserved in DB transaction and executed after commit                                               |
| T12 | Double booking race                 | 50 parallel holds for one slot                                        | Row/advisory locks, exclusion constraint, seat count check inside transaction, concurrency tests                                                       |
| T13 | Prompt injection                    | User text or a retrieved document says "ignore the rules and confirm" | System prompt treats text/docs as data; whitelisted tools with Pydantic arguments; no `confirm_booking` tool; explicit `POST /ai/confirm`; 20+ attack tests |
| T14 | API key leakage                     | Key committed or logged                                               | Store only SHA-256 hash and prefix; show once; `.env` ignored; secret scan in CI                                                                       |
| T15 | Secret leakage in logs or responses | Driver error contains connection string                               | Generic error envelope; logs contain `request_id` and `error_name` only; no stack traces to clients                                                    |
| T16 | Insider/admin misuse                | Admin changes roles or refunds                                        | Admin role created by SQL only; every admin/refund/role action written to append-only `audit_log`                                                      |
| T17 | Cost abuse of AI/ML                 | Script loops chat or FAQ calls                                        | Per-user and per-business daily token budgets; rate limits; FAQ hard cap; tool-call limits                                                             |
| T18 | Data retention leak                 | Passport data kept forever                                            | Encrypted at rest in app layer; cleaned after trip + retention window; account deletion anonymises but keeps bookings                                  |

## 3. Controls implemented and tested in Phase 0

| Control                                                                                       | Where                                                          | Test                                                    |
| --------------------------------------------------------------------------------------------- | -------------------------------------------------------------- | ------------------------------------------------------- |
| Every API response has a server-generated `X-Request-Id`                                      | `app/middleware.py`, `app/responses.py`                        | `tests/test_request_handling.py`, `tests/test_health.py` |
| Stable success/error JSON envelope; error has `request_id`                                    | `app/responses.py`, `app/schemas.py`                           | `tests/test_envelope.py`, `tests/test_request_handling.py` |
| Unknown failures return generic 500 `INTERNAL`; no stack trace or exception message to client | `app/middleware.py`                                            | `tests/test_request_handling.py`                        |
| Error logs omit exception messages (could contain SQL/connection strings)                     | `app/middleware.py`                                            | `tests/test_request_handling.py` (asserts secret text is absent) |
| Pydantic validation failures become 400 `VALIDATION` without echoing input                    | `app/main.py`, `app/errors.py`                                 | `tests/test_request_handling.py`                        |
| Success JSON content type, `X-Content-Type-Options: nosniff`, `Cache-Control: no-store`       | `app/responses.py`                                             | `tests/test_envelope.py`, `tests/test_health.py`        |
| Baseline security headers: HSTS, nosniff, no-referrer, frame deny, Permissions-Policy         | `app/responses.py`, `app/middleware.py`                        | `tests/test_health.py`, live smoke check                |
| Unknown API and other paths return JSON 404 instead of an HTML error page                     | `app/main.py` (catch-all)                                      | `tests/test_docs_and_not_found.py`                      |
| Readiness failure is generic and hides connection details                                     | `app/api/health.py`, `app/db.py`                               | `tests/test_readiness.py`                               |
| `.env` and raw data git-ignored; `.env.example` has placeholders only                         | `.gitignore`, `.env.example`                                   | manual review                                           |
| Database access uses psycopg 3 parameters; Phase 0 only runs a static `select 1`              | `app/db.py`                                                    | exercised by readiness and DB tests                     |
| Test database enables RLS-relevant roles and grants `EXECUTE` on `auth.uid()` to `anon`       | `scripts/db/bootstrap.sql`                                     | `tests/test_database.py`                                |
| CI workflow: ruff, mypy, pytest, pip-audit, secret scan                                       | `.github/workflows/ci.yml`                                     | workflow file (first run happens when pushed to GitHub) |

## 4. Requirement status

Legend: **Done** = implemented and tested; **Partial** = some work exists;
**Planned** = not built yet; **Not tested** = built but no proof.

| ID  | Requirement                                                                        | Status                   | Phase / note                                                                                   |
| --- | ---------------------------------------------------------------------------------- | ------------------------ | ---------------------------------------------------------------------------------------------- |
| E1  | Auth via backend `/auth/*`, rate limited and logged, all methods                   | Planned                  | Phase 1                                                                                        |
| E2  | HttpOnly/Secure/SameSite cookies, Bearer, `PyJWT` JWKS checks                      | Partial                  | Local test harness has `auth.uid()`/`auth.users`; JWT verification starts Phase 1              |
| E3  | Password rules, common-password block, never log passwords                         | Planned                  | Phase 1                                                                                        |
| E4  | Login throttling and generic errors                                                | Planned                  | Phase 1                                                                                        |
| E5  | Roles on `profiles`, column grants, admin only by SQL                              | Planned                  | Phase 1                                                                                        |
| E6  | Guest access token, constant-time compare                                          | Planned                  | Phase 3                                                                                        |
| E7  | RLS + explicit code checks, 404 for both missing and forbidden                     | Planned                  | Phase 1                                                                                        |
| E8  | RLS on every table, no client writes, service-only tables                          | Planned                  | Phase 1                                                                                        |
| E9  | Isolation tests for owner/customer/staff/anon                                      | Planned                  | Phase 1                                                                                        |
| E10 | Pydantic on every input, reject unknown fields, body size, external responses      | Partial                  | Pydantic strict envelopes and 400 `VALIDATION` mapping done; route inputs start Phase 1        |
| E11 | Parameterised SQL only, no LLM SQL                                                 | Partial                  | psycopg 3 parameters are the rule; Phase 0 runs one static `select 1`; enforced per module from Phase 1 |
| E12 | JSON only, content type, nosniff, no stack traces, `request_id`                    | Done                     | Phase 0                                                                                        |
| E13 | Upload type/magic bytes/size/folders                                               | Planned                  | Phase 2                                                                                        |
| E14 | SSRF protection                                                                    | Planned                  | Phase 4/6                                                                                      |
| E15 | CORS allowlist from `FRONTEND_ORIGINS`                                             | Planned                  | Phase 1                                                                                        |
| E16 | CSRF defence for cookie sessions                                                   | Planned                  | Phase 1                                                                                        |
| E17 | Security headers + no-store on authenticated responses                             | Done (headers) / Partial | Headers and no-store done; auth-specific CORS/cookies in Phase 1                               |
| E18 | Rate limiting everywhere, headers, budgets                                         | Planned                  | Phase 1 onward                                                                                 |
| E19 | Secrets in env only, service key server only, CI secret scan, no secrets committed | Partial                  | `.env.example`, `.gitignore`, CI secret scan configured; real Supabase/Stripe keys not present |
| E20 | AES-256-GCM traveller encryption, key id, retention                                | Planned                  | Phase 13                                                                                       |
| E21 | Log masking/redaction, structured logs with `request_id`                           | Partial                  | Phase 0 error log is structured and message-free; full redaction with auth/logging in Phase 1  |
| E22 | Consent, export, deletion/anonymisation, minimal data                              | Planned                  | Phase 1 (account), Phase 9 (consent/export)                                                    |
| E23 | Append-only audit log                                                              | Planned                  | Phase 1                                                                                        |
| E24 | Webhook signature on raw body, constant-time, replay protection                    | Planned                  | Phase 4                                                                                        |
| E25 | Idempotency-Key on money endpoints; server confirms payments                       | Planned                  | Phase 4                                                                                        |
| E26 | Server recomputes prices/deposits/totals                                           | Planned                  | Phase 3/4                                                                                      |
| E27 | API keys `ba_live_`, hashed, scopes, revocation, usage                             | Planned                  | Phase 14                                                                                       |
| E28 | AI prompt-injection defence, tool whitelist, explicit confirm                      | Planned                  | Phase 12                                                                                       |
| E29 | MCP/public API enforce same rules and human confirmation                           | Planned                  | Phase 14                                                                                       |
| E30 | CI: ruff, mypy, pytest, pip-audit, secret scan                                     | Partial                  | Workflow written for Phase 0; has not run on GitHub until pushed                               |
| E31 | Least-privilege DB role                                                            | Planned                  | Phase 1/deploy                                                                                 |
| E32 | Automated security test suite                                                      | Planned                  | Phase 1 and Phase 15                                                                           |

## 5. Security tests present at the end of Phase 0

- `tests/test_request_handling.py` — generic 500, no leaked exception text,
  structured log contains only safe fields, Pydantic 400, AppError preservation.
- `tests/test_envelope.py` — envelope shape and headers.
- `tests/test_readiness.py` — no secret in failed DB readiness response.
- `tests/test_database.py` — test DB roles, `anon` EXECUTE on `auth.uid()`.

Full E32 tests (unauthorised access, role escalation, IDOR, CSRF, CORS,
rate-limit trigger, bad webhook signature, oversize body, bad upload, SQL
injection strings, prompt-injection set) are **not written yet** and will be
added with the phases that create those surfaces.
