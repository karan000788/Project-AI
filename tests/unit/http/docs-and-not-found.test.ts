import { NextRequest } from 'next/server';
import { describe, expect, it } from 'vitest';
import { GET as docsGet } from '@/app/api/docs/route';
import { GET as openapiGet } from '@/app/api/docs/openapi/route';
import {
  DELETE as notFoundDelete,
  GET as notFoundGet,
  PATCH as notFoundPatch,
  POST as notFoundPost,
} from '@/app/api/[...notFound]/route';
import { ErrorEnvelopeSchema } from '@/lib/http/envelope';

describe('API documentation routes', () => {
  it('serves the documentation HTML shell at /api/docs', async () => {
    const response = await docsGet(new NextRequest('http://localhost/api/docs'));
    const html = await response.text();

    expect(response.status).toBe(200);
    expect(response.headers.get('content-type')).toBe('text/html; charset=utf-8');
    expect(response.headers.get('x-request-id')).toBeTruthy();
    expect(html).toContain('BookAnything API Reference');
    expect(html).toContain('/api/docs/openapi');
  });

  it('serves the generated YAML at /api/docs/openapi', async () => {
    const response = await openapiGet(new NextRequest('http://localhost/api/docs/openapi'));
    const text = await response.text();

    expect(response.status).toBe(200);
    expect(response.headers.get('content-type')).toBe('application/yaml; charset=utf-8');
    expect(text).toContain('openapi: 3.1.0');
    expect(text).toContain('/api/health');
  });
});

describe('unknown API routes', () => {
  const methods = [
    ['GET', notFoundGet],
    ['POST', notFoundPost],
    ['DELETE', notFoundDelete],
    ['PATCH', notFoundPatch],
  ] as const;

  for (const [method, handler] of methods) {
    it(`${method} returns a JSON 404 envelope`, async () => {
      const response = await handler(
        new NextRequest('http://localhost/api/v1/unknown', { method }),
        {
          params: Promise.resolve({ notFound: ['v1', 'unknown'] }),
        },
      );
      const body = ErrorEnvelopeSchema.parse(await response.json());

      expect(response.status).toBe(404);
      expect(body.error.code).toBe('NOT_FOUND');
      expect(body.error.request_id).toBe(response.headers.get('x-request-id'));
    });
  }
});
