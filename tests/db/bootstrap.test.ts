import postgres from 'postgres';
import { afterAll, beforeAll, describe, expect, it } from 'vitest';
import { TEST_DATABASE_URL } from '../helpers/test-db';

const sql = postgres(TEST_DATABASE_URL, { max: 2, onnotice: () => {} });

beforeAll(async () => {
  await sql`select 1 as ok`;
});

afterAll(async () => {
  await sql.end({ timeout: 5 });
});

describe('test database bootstrap', () => {
  it('creates the three Supabase roles with the right flags', async () => {
    const rows = await sql<{ rolname: string; rolcanlogin: boolean; rolbypassrls: boolean }[]>`
      select rolname, rolcanlogin, rolbypassrls
      from pg_roles
      where rolname in ('anon', 'authenticated', 'service_role')
      order by rolname
    `;

    expect(rows).toEqual([
      { rolname: 'anon', rolcanlogin: false, rolbypassrls: false },
      { rolname: 'authenticated', rolcanlogin: false, rolbypassrls: false },
      { rolname: 'service_role', rolcanlogin: false, rolbypassrls: true },
    ]);
  });

  it('creates the auth, storage, extensions and migration schemas', async () => {
    const rows = await sql<{ schema_name: string }[]>`
      select schema_name
      from information_schema.schemata
      where schema_name in ('auth', 'storage', 'extensions', 'supabase_migrations', 'public')
      order by schema_name
    `;

    expect(rows.map((row) => row.schema_name)).toEqual([
      'auth',
      'extensions',
      'public',
      'storage',
      'supabase_migrations',
    ]);
  });

  it('enables the required PostgreSQL extensions', async () => {
    const rows = await sql<{ extname: string }[]>`
      select extname
      from pg_extension
      where extname in ('pgcrypto', 'btree_gist', 'pg_trgm')
      order by extname
    `;

    expect(rows.map((row) => row.extname)).toEqual(['btree_gist', 'pg_trgm', 'pgcrypto']);
  });

  it('implements auth.uid() and allows anon to execute it (RLS gotcha)', async () => {
    const userId = '22222222-2222-4222-8222-222222222222';

    const result = await sql.begin(async (tx) => {
      await tx.unsafe(`set local role anon`);
      await tx`select set_config('request.jwt.claim.sub', ${userId}, true)`;
      return tx<{ uid: string | null }[]>`select auth.uid()::text as uid`;
    });

    expect(result[0]?.uid).toBe(userId);
  });

  it('returns null from auth.uid() when no user is set', async () => {
    const rows = await sql<{ uid: string | null }[]>`select auth.uid()::text as uid`;
    expect(rows[0]?.uid).toBeNull();
  });

  it('provides storage helper functions with Supabase-compatible behaviour', async () => {
    const rows = await sql<{ folders: string[]; filename: string; extension: string }[]>`
      select
        storage.foldername('business-1/service/photo.JPG') as folders,
        storage.filename('business-1/service/photo.JPG') as filename,
        storage.extension('business-1/service/photo.JPG') as extension
    `;

    expect(rows[0]).toEqual({
      folders: ['business-1', 'service'],
      filename: 'photo.JPG',
      extension: 'jpg',
    });
  });

  it('has the migration tracking table', async () => {
    const rows = await sql<{ table_name: string }[]>`
      select table_name
      from information_schema.tables
      where table_schema = 'supabase_migrations' and table_name = 'schema_migrations'
    `;

    expect(rows).toHaveLength(1);
    const count = await sql<{ count: number }[]>`
      select count(*)::int as count from supabase_migrations.schema_migrations
    `;
    expect(count[0]?.count).toBeGreaterThanOrEqual(0);
  });
});
