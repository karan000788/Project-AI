# Open questions for the owner

Questions are numbered and never deleted. An answer can be written below the
question or turned into a decision in `DECISIONS.md`.

## Before Phase 0 / Part O

All Part O questions were answered on 2026-12-29. See the table at the top of
`docs/DECISIONS.md`.

## After Phase 0

### Q-001 — Supabase region and credentials

You confirmed a Supabase project exists, but no project URL, keys or region
were provided to the build environment. Phase 0 works with the local
PostgreSQL test database. Before Phase 1's Supabase Auth/Storage/Realtime
integration tests can run against the real project, please add these to
`.env.local` (not to chat or git):

- `SUPABASE_URL`
- `SUPABASE_ANON_KEY`
- `SUPABASE_SERVICE_ROLE_KEY`
- `DATABASE_URL` (direct or session connection, not the transaction pooler)

**Safe default used:** local Supabase-like PostgreSQL only; real Supabase
integration is **untested**.

### Q-002 — `INTERNAL` error code

The G1 error-code list does not include a code for HTTP 500. I added `INTERNAL`
(HTTP 500) and documented it. Is that acceptable, or would you prefer another
name (for example `SERVER_ERROR`)?

**Safe default used:** `INTERNAL`.

### Q-003 — Owner data files are missing from the workspace

None of these files were found anywhere in the project folder on 2026-12-29:

- `01_Kaggle_noshow_eda_1.ipynb`
- `Airports.ipynb`, `Airports_data.ipynb`, `airports.csv`
- `Reviews_FAQs.ipynb`, `yelp.csv`

Exact placement steps are in `docs/data/DATA_AUDIT.md`. Phase 0 does not need
the data, so this does not block the gate, but Phase 11 (no-show model) and
Phase 7 (airports) need the files.

### Q-004 — Payment test keys

You said Stripe and Razorpay test keys are ready, but they were not present
in the build environment. Please add them to `.env.local` when Phase 4 starts:

- `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET`
- `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET`

**Safe default used:** fake provider and offline signature tests. Real sandbox
calls are **untested** until keys exist.

### Q-005 — pgvector for Phase 11

The local PostgreSQL 15 installation has `pgcrypto`, `btree_gist` and
`pg_trgm`, but not `pgvector`. Phase 11 needs `vector` columns for
`business_docs` and semantic search.

Do you want to:

1. run vector tests on the existing Supabase project, or
2. have me install/build pgvector for the local PostgreSQL 15 before Phase 11?

**Safe default used for now:** bootstrap creates `vector` only if it is
available; Phase 11 is not started until this is resolved.

### Q-006 — Not approved, still waiting (from G10)

These remain **not built** until you explicitly approve them:

- image `blurhash` generation (Python `blurhash` package planned),
- `GET /public/availability/days` month overview,
- Nominatim geocoding proxy,
- text-to-speech endpoint.

**Safe default used:** none of them are built.
