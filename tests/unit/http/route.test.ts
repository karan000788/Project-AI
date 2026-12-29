import { NextRequest } from 'next/server';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { z } from 'zod';
import { AppError } from '@/lib/http/errors';
import { ErrorEnvelopeSchema } from '@/lib/http/envelope';
import { defineRoute } from '@/lib/http/route';

const request = new NextRequest('http://localhost/api/test');

afterEach(() => {
  vi.restoreAllMocks();
});

describe('defineRoute', () => {
  it('adds a generated request id to raw handler responses', async () => {
    const GET = defineRoute(async () => new Response('ok', { status: 200 }));
    const response = await GET(request);
    const requestId = response.headers.get('x-request-id');

    expect(response.status).toBe(200);
    expect(requestId).toMatch(/^[0-9a-f-]{36}$/);
    expect(response.headers.get('cache-control')).toBe('no-store');
    expect(response.headers.get('x-content-type-options')).toBe('nosniff');
  });

  it('generates a different request id for each call', async () => {
    const GET = defineRoute(async (_req, { requestId }) =>
      Response.json({ data: { requestId }, meta: { request_id: requestId } }),
    );
    const first = await GET(request);
    const second = await GET(request);

    expect(first.headers.get('x-request-id')).not.toBe(second.headers.get('x-request-id'));
  });

  it('turns unknown failures into a generic 500 without leaking details', async () => {
    const log = vi.spyOn(console, 'error').mockImplementation(() => {});
    const GET = defineRoute(async () => {
      throw new Error('password=hunter2 in SQL connection string');
    });

    const response = await GET(request);
    const body = ErrorEnvelopeSchema.parse(await response.json());

    expect(response.status).toBe(500);
    expect(body.error.code).toBe('INTERNAL');
    expect(body.error.message).toBe('An unexpected error occurred.');
    expect(body.error.details).toBeNull();
    expect(body.error.request_id).toBe(response.headers.get('x-request-id'));
    expect(JSON.stringify(body)).not.toContain('hunter2');
    expect(JSON.stringify(body)).not.toContain('SQL');

    const logged = String(log.mock.calls[0]?.[0]);
    expect(JSON.parse(logged)).toMatchObject({
      level: 'error',
      event: 'request_failed',
      error_name: 'Error',
      request_id: body.error.request_id,
    });
    expect(logged).not.toContain('hunter2');
  });

  it('turns ZodError into a 400 VALIDATION envelope with safe issue paths', async () => {
    const GET = defineRoute(async () => {
      z.object({ party_size: z.number().int().min(1).max(20) })
        .strict()
        .parse({ party_size: 0 });
      return new Response('unreachable');
    });

    const response = await GET(request);
    const body = ErrorEnvelopeSchema.parse(await response.json());

    expect(response.status).toBe(400);
    expect(body.error.code).toBe('VALIDATION');
    expect(body.error.details).toEqual({
      issues: [{ path: ['party_size'], code: 'too_small', message: expect.any(String) }],
    });
  });

  it('preserves AppError codes, status and details', async () => {
    const GET = defineRoute(async () => {
      throw new AppError('POLICY_VIOLATION', {
        message: 'Cancellation window has passed.',
        details: { hours_before_start: 12 },
      });
    });

    const response = await GET(request);
    const body = ErrorEnvelopeSchema.parse(await response.json());

    expect(response.status).toBe(422);
    expect(body.error).toMatchObject({
      code: 'POLICY_VIOLATION',
      message: 'Cancellation window has passed.',
      details: { hours_before_start: 12 },
    });
  });

  it('does not log expected 4xx AppErrors as server errors', async () => {
    const log = vi.spyOn(console, 'error').mockImplementation(() => {});
    const GET = defineRoute(async () => {
      throw new AppError('NOT_FOUND');
    });

    await GET(request);
    expect(log).not.toHaveBeenCalled();
  });

  it('passes awaited dynamic params to the handler', async () => {
    const GET = defineRoute<{ id: string }>(async (_req, { params, requestId }) =>
      Response.json({ data: { id: params.id }, meta: { request_id: requestId } }),
    );
    const response = await GET(new NextRequest('http://localhost/api/items/abc'), {
      params: Promise.resolve({ id: 'abc' }),
    });

    expect(await response.json()).toMatchObject({ data: { id: 'abc' } });
  });
});
