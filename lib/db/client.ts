import 'server-only';
import postgres, { type Sql } from 'postgres';
import { AppError } from '@/lib/http/errors';

// Next.js hot reloads modules in development. Keeping one pool on globalThis
// avoids opening a new pool on every edit.
const globalForDatabase = globalThis as unknown as {
  __bookanythingSql?: Sql;
};

function createSql(url: string): Sql {
  return postgres(url, {
    max: 5,
    idle_timeout: 20,
    connect_timeout: 10,
    // bigint columns are numeric IDs or money in minor units. They are always
    // far below Number.MAX_SAFE_INTEGER, so converting to number is safe.
    types: {
      bigint: {
        to: 20,
        from: [20],
        serialize: (value: number) => value.toString(),
        parse: (value: string) => Number(value),
      },
    },
  });
}

export function getSql(): Sql {
  if (globalForDatabase.__bookanythingSql) {
    return globalForDatabase.__bookanythingSql;
  }

  const url = process.env.DATABASE_URL;
  if (!url) {
    throw new AppError('NOT_CONFIGURED', { message: 'Database is not configured.' });
  }

  const sql = createSql(url);
  if (process.env.NODE_ENV !== 'production') {
    globalForDatabase.__bookanythingSql = sql;
  }
  return sql;
}

export interface DatabaseCheck {
  ok: boolean;
  latency_ms: number;
}

/** Never throws: readiness checks report a boolean instead of leaking driver errors. */
export async function checkDatabase(): Promise<DatabaseCheck> {
  const startedAt = performance.now();

  try {
    const sql = getSql();
    await sql`select 1 as ok`;
    return { ok: true, latency_ms: Math.round(performance.now() - startedAt) };
  } catch {
    return { ok: false, latency_ms: Math.round(performance.now() - startedAt) };
  }
}

export async function closeSql(): Promise<void> {
  if (!globalForDatabase.__bookanythingSql) {
    return;
  }
  await globalForDatabase.__bookanythingSql.end({ timeout: 5 });
  delete globalForDatabase.__bookanythingSql;
}
