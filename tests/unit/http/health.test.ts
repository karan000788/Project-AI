import { NextRequest } from 'next/server';
import { describe, expect, it } from 'vitest';
import { GET as healthGet } from '@/app/api/health/route';
import { HealthResponseSchema } from '@/lib/http/health';

describe('GET /api/health', () => {
  it('returns a valid success envelope', async () => {
    const response = await healthGet(new NextRequest('http://localhost/api/health'));
    const body = HealthResponseSchema.parse(await response.json());

    expect(response.status).toBe(200);
    expect(response.headers.get('content-type')).toBe('application/json; charset=utf-8');
    expect(response.headers.get('x-request-id')).toBe(body.meta.request_id);
    expect(response.headers.get('cache-control')).toBe('no-store');
    expect(response.headers.get('strict-transport-security')).toContain('max-age=');
    expect(body.data.status).toBe('ok');
    expect(body.data.service).toBe('bookanything-backend');
    expect(body.data.version).toBe('0.1.0');
    expect(body.data.uptime_seconds).toBeGreaterThanOrEqual(0);
    expect(Number.isNaN(Date.parse(body.data.timestamp))).toBe(false);
  });

  it('does not cache the health response', async () => {
    const response = await healthGet(new NextRequest('http://localhost/api/health'));
    expect(response.headers.get('pragma')).toBeNull();
    expect(response.headers.get('cache-control')).toBe('no-store');
    expect(response.headers.get('x-content-type-options')).toBe('nosniff');
    expect(response.headers.get('x-frame-options')).toBe('DENY');
  });
});
