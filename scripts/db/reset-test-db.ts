/**
 * Recreates the local test database from empty:
 *   1. finds PostgreSQL (TEST_DATABASE_URL, local instance or Docker),
 *   2. drops and creates the test database,
 *   3. applies scripts/db/bootstrap.sql,
 *   4. applies every supabase/migrations/*.sql in filename order.
 *
 * Usage:
 *   npm run db:test:reset
 *   TEST_DATABASE_URL=postgres://... npm run db:test:reset
 *
 * This script never touches DATABASE_URL. Only the test database is reset.
 */
import { spawnSync } from 'node:child_process';
import { readdir, readFile } from 'node:fs/promises';
import path from 'node:path';
import postgres from 'postgres';

const DEFAULT_TEST_PASSWORD = process.env.TEST_DB_PASSWORD ?? 'bookanything_test';
const DEFAULT_TEST_PORT = Number(process.env.TEST_DB_PORT ?? '54329');
const DEFAULT_TEST_DATABASE = process.env.TEST_DB_NAME ?? 'bookanything_test';
const DOCKER_CONTAINER = process.env.TEST_DB_CONTAINER ?? 'bookanything-test-db';
const DATABASE_NAME_PATTERN = /^[a-z_][a-z0-9_]*$/;

interface TargetDatabase {
  adminUrl: string;
  databaseName: string;
  targetUrl: string;
  source: 'env' | 'local' | 'docker';
  stopDocker?: () => void;
}

function replaceDatabaseName(url: string, databaseName: string): string {
  const parsed = new URL(url);
  parsed.pathname = `/${databaseName}`;
  return parsed.toString();
}

function validateDatabaseName(name: string): string {
  if (!DATABASE_NAME_PATTERN.test(name)) {
    throw new Error(
      `Invalid test database name "${name}". Use lowercase letters, digits and underscores only.`,
    );
  }
  return name;
}

function databaseNameFromUrl(url: string): string {
  const parsed = new URL(url);
  return validateDatabaseName(decodeURIComponent(parsed.pathname.replace(/^\//, '')));
}

async function canConnect(url: string): Promise<boolean> {
  const sql = postgres(url, { max: 1, connect_timeout: 2, onnotice: () => {} });
  try {
    await sql`select 1 as ok`;
    return true;
  } catch {
    return false;
  } finally {
    await sql.end({ timeout: 2 }).catch(() => {});
  }
}

async function resolveTarget(): Promise<TargetDatabase> {
  const explicitUrl = process.env.TEST_DATABASE_URL;
  if (explicitUrl) {
    const databaseName = databaseNameFromUrl(explicitUrl);
    return {
      adminUrl: replaceDatabaseName(explicitUrl, 'postgres'),
      databaseName,
      targetUrl: explicitUrl,
      source: 'env',
    };
  }

  const localAdminUrl = `postgres://postgres:${encodeURIComponent(DEFAULT_TEST_PASSWORD)}@127.0.0.1:${DEFAULT_TEST_PORT}/postgres`;
  if (await canConnect(localAdminUrl)) {
    return {
      adminUrl: localAdminUrl,
      databaseName: validateDatabaseName(DEFAULT_TEST_DATABASE),
      targetUrl: replaceDatabaseName(localAdminUrl, validateDatabaseName(DEFAULT_TEST_DATABASE)),
      source: 'local',
    };
  }

  const dockerAdminUrl = `postgres://postgres:${encodeURIComponent(DEFAULT_TEST_PASSWORD)}@127.0.0.1:${DEFAULT_TEST_PORT}/postgres`;
  const dockerCheck = spawnSync('docker', ['info'], { encoding: 'utf8' });
  if (dockerCheck.status !== 0) {
    throw new Error(
      [
        'No test PostgreSQL is available.',
        `Tried 127.0.0.1:${DEFAULT_TEST_PORT} and Docker, but neither worked.`,
        'Options:',
        '  1. Start Docker Desktop, then run `npm run db:test:reset` again.',
        '  2. Run a PostgreSQL 15+ server and set TEST_DATABASE_URL.',
        '  3. Install PostgreSQL locally on port 54329 with password bookanything_test.',
      ].join('\n'),
    );
  }

  const existing = spawnSync('docker', ['inspect', DOCKER_CONTAINER], { encoding: 'utf8' });
  if (existing.status === 0) {
    spawnSync('docker', ['start', DOCKER_CONTAINER], { encoding: 'utf8' });
  } else {
    const run = spawnSync(
      'docker',
      [
        'run',
        '-d',
        '--name',
        DOCKER_CONTAINER,
        '-e',
        `POSTGRES_PASSWORD=${DEFAULT_TEST_PASSWORD}`,
        '-p',
        `${DEFAULT_TEST_PORT}:5432`,
        'postgres:15-alpine',
      ],
      { encoding: 'utf8' },
    );
    if (run.status !== 0) {
      throw new Error(`Could not start the test PostgreSQL container: ${run.stderr.trim()}`);
    }
  }

  let ready = false;
  for (let attempt = 0; attempt < 30; attempt += 1) {
    if (await canConnect(dockerAdminUrl)) {
      ready = true;
      break;
    }
    await new Promise((resolve) => setTimeout(resolve, 1_000));
  }
  if (!ready) {
    throw new Error(
      `The Docker test database did not become ready. Check "docker logs ${DOCKER_CONTAINER}".`,
    );
  }

  return {
    adminUrl: dockerAdminUrl,
    databaseName: validateDatabaseName(DEFAULT_TEST_DATABASE),
    targetUrl: replaceDatabaseName(dockerAdminUrl, validateDatabaseName(DEFAULT_TEST_DATABASE)),
    source: 'docker',
  };
}

function quoteIdentifier(name: string): string {
  // The name was validated against a strict pattern, so double quotes are enough.
  return `"${name}"`;
}

function quoteLiteral(value: string): string {
  return `'${value.replaceAll("'", "''")}'`;
}

async function migrationFiles(): Promise<string[]> {
  const directory = path.join(process.cwd(), 'supabase', 'migrations');
  let names: string[];
  try {
    names = await readdir(directory);
  } catch {
    return [];
  }
  return names.filter((name) => name.endsWith('.sql')).sort();
}

async function applySqlFile(
  sql: ReturnType<typeof postgres>,
  filePath: string,
  migration?: { version: string; name: string },
): Promise<void> {
  const text = await readFile(filePath, 'utf8');

  if (!migration) {
    // The simple protocol accepts several statements in one request, which is
    // required for bootstrap.sql. Never pass interpolated user input here.
    await sql.unsafe(text).simple();
    return;
  }

  const version = migration.version.replaceAll("'", "''");
  const name = migration.name.replaceAll("'", "''");

  // Apply each migration and record it in one implicit transaction.
  const script = [
    'begin;',
    text,
    text.trimEnd().endsWith(';') ? '' : ';',
    `insert into supabase_migrations.schema_migrations (version, name) values (${quoteLiteral(version)}, ${quoteLiteral(name)});`,
    'commit;',
  ].join('\n');

  await sql.unsafe(script).simple();
}

async function main(): Promise<void> {
  const target = await resolveTarget();

  const admin = postgres(target.adminUrl, { max: 1, onnotice: () => {} });
  const targetSql = postgres(target.targetUrl, { max: 1, onnotice: () => {} });

  try {
    await admin.unsafe(
      `drop database if exists ${quoteIdentifier(target.databaseName)} with (force)`,
    );
    await admin.unsafe(`create database ${quoteIdentifier(target.databaseName)}`);

    await applySqlFile(targetSql, path.join(process.cwd(), 'scripts', 'db', 'bootstrap.sql'));

    const files = await migrationFiles();
    for (const file of files) {
      const match = /^(\d+)[_-](.+)\.sql$/.exec(file);
      if (!match || !match[1] || !match[2]) {
        throw new Error(
          `Migration "${file}" must be named like 0001_create_core.sql (number, underscore, name).`,
        );
      }
      const version = match[1];
      const name = match[2];
      await applySqlFile(targetSql, path.join(process.cwd(), 'supabase', 'migrations', file), {
        version,
        name,
      });
      console.log(`  applied migration ${file}`);
    }

    console.log('Test database reset complete.');
    console.log(`  source:    ${target.source}`);
    console.log(`  database:  ${target.databaseName}`);
    console.log(`  migrations applied: ${files.length}`);
  } finally {
    await targetSql.end({ timeout: 5 }).catch(() => {});
    await admin.end({ timeout: 5 }).catch(() => {});
  }
}

main().catch((error: unknown) => {
  const message = error instanceof Error ? error.message : String(error);
  console.error(`Test database reset failed: ${message}`);
  process.exitCode = 1;
});
