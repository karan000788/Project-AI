/**
 * Local test database connection string. This password is only for the
 * disposable database created by scripts/db/reset-test-db.ts.
 */
export const TEST_DATABASE_URL =
  process.env.TEST_DATABASE_URL ??
  'postgres://postgres:bookanything_test@127.0.0.1:54329/bookanything_test';
