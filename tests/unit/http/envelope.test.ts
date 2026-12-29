import { describe, expect, it } from 'vitest';
import {
  ErrorEnvelopeSchema,
  errorResponse,
  MetaSchema,
  successResponse,
  successEnvelopeSchema,
} from '@/lib/http/envelope';
import { z } from 'zod';

const requestId = '11111111-1111-4111-8111-111111111111';

describe('response envelope', () => {
  it('wraps success data in data + meta with request id and security headers', async () => {
    const response = successResponse({ answer: 42 }, requestId);
    const body = await response.json();

    expect(response.status).toBe(200);
    expect(response.headers.get('content-type')).toBe('application/json; charset=utf-8');
    expect(response.headers.get('x-request-id')).toBe(requestId);
    expect(response.headers.get('cache-control')).toBe('no-store');
    expect(response.headers.get('x-content-type-options')).toBe('nosniff');
    expect(response.headers.get('x-frame-options')).toBe('DENY');
    expect(response.headers.get('referrer-policy')).toBe('no-referrer');
    expect(body).toEqual({ data: { answer: 42 }, meta: { request_id: requestId } });
    expect(MetaSchema.parse(body.meta)).toEqual(body.meta);
  });

  it('keeps pagination and server time in meta when supplied', async () => {
    const now = '2026-01-02T03:04:05.000Z';
    const response = successResponse([], requestId, {
      meta: { page: 2, page_size: 25, total: 51, server_time: now },
    });
    const body = await response.json();

    expect(body.meta).toEqual({
      request_id: requestId,
      page: 2,
      page_size: 25,
      total: 51,
      server_time: now,
    });
  });

  it('builds a strict schema for a success envelope', () => {
    const schema = successEnvelopeSchema(z.object({ id: z.string() }).strict());
    expect(schema.safeParse({ data: { id: 'abc' }, meta: { request_id: requestId } }).success).toBe(
      true,
    );
    expect(
      schema.safeParse({ data: { id: 'abc', extra: true }, meta: { request_id: requestId } })
        .success,
    ).toBe(false);
  });

  it('uses the error envelope shape with details = null by default', async () => {
    const response = errorResponse(requestId, {
      status: 403,
      code: 'FORBIDDEN',
      message: 'Not allowed.',
    });
    const body = ErrorEnvelopeSchema.parse(await response.json());

    expect(response.status).toBe(403);
    expect(body).toEqual({
      error: {
        code: 'FORBIDDEN',
        message: 'Not allowed.',
        details: null,
        request_id: requestId,
      },
    });
    expect(Object.keys(body)).toEqual(['error']);
  });

  it('keeps error details and custom headers', async () => {
    const response = errorResponse(requestId, {
      status: 429,
      code: 'RATE_LIMITED',
      message: 'Slow down.',
      details: { retry_after_seconds: 30 },
      headers: { 'Retry-After': '30' },
    });
    const body = ErrorEnvelopeSchema.parse(await response.json());

    expect(response.headers.get('retry-after')).toBe('30');
    expect(body.error.details).toEqual({ retry_after_seconds: 30 });
  });
});
