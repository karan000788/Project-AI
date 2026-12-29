import { NextRequest } from 'next/server';
import { afterEach, describe, expect, it } from 'vitest';
import { GET as readinessGet } from '@/app/api/health/ready/route';
import { closeSql } from '@/lib/db/client';
import { ErrorEnvelopeSchema } from '@/lib/http/envelope';
import { ReadinessResponseSchema } from '@/lib/http/health';
import { TEST_DATABASE_URL } from '../../helpers/test-db';

const originalDatabaseUrl = process.env.DATABASE_URL;

afterEach(async () => {
  await closeSql();
  if (originalDatabaseUrl === undefined) {
    delete process.env.DATABASE_URL;
  } else {
    process.env.DATABASE_URL = originalDatabaseUrl;
  }
});

describe('GET /api/health/ready', () => {
  it('returns 503 with a generic error envelope when the database is not configured', async () => {
    delete process.env.DATABASE_URL;

    const response = await readinessGet(new NextRequest('http://localhost/api/health/ready'));
    const body = ErrorEnvelopeSchema.parse(await response.json());

    expect(response.status).toBe(503);
    expect(body.error.code).toBe('NOT_CONFIGURED');
    expect(body.error.message).toBe('The service is not ready.');
    expect(body.error.details).toEqual({ checks: { database: 'unavailable' } });
    expect(response.headers.get('x-request-id')).toBe(body.error.request_id);
  });

  it('returns 200 when PostgreSQL answers', async () => {
    process.env.DATABASE_URL = TEST_DATABASE_URL;

    const response = await readinessGet(new NextRequest('http://localhost/api/health/ready'));
    const body = ReadinessResponseSchema.parse(await response.json());

    expect(response.status).toBe(200);
    expect(body.data.status).toBe('ready');
    expect(body.data.checks.database).toBe('ok');
    expect(body.data.database_latency_ms).toBeGreaterThanOrEqual(0);
  });

  it('returns a safe 503 when the database URL is unreachable', async () => {
    process.env.DATABASE_URL =
      'postgres://postgres:super-secret-password@127.0.0.1:1/bookanything_test';

    const response = await readinessGet(new NextRequest('http://localhost/api/health/ready'));
    const text = await response.text();

    expect(response.status).toBe(503);
    expect(text).not.toContain('super-secret-password');
    expect(ErrorEnvelopeSchema.parse(JSON.parse(text)).error.code).toBe('NOT_CONFIGURED');
  });
});
