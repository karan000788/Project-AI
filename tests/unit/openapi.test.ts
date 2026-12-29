import { describe, expect, it } from 'vitest';
import { buildOpenApiDocument } from '@/lib/http/openapi/registry';

describe('OpenAPI document builder', () => {
  const document = buildOpenApiDocument() as {
    openapi: string;
    info: { title: string; version: string };
    paths: Record<string, Record<string, unknown>>;
    components?: { schemas?: Record<string, unknown> };
  };

  it('uses OpenAPI 3.1 and identifies the API', () => {
    expect(document.openapi).toBe('3.1.0');
    expect(document.info.title).toBe('BookAnything API');
    expect(document.info.version).toBe('0.1.0');
  });

  it('registers the Phase 0 system endpoints', () => {
    expect(Object.keys(document.paths).sort()).toEqual(['/api/health', '/api/health/ready']);
    expect(document.paths['/api/health']?.get).toBeTruthy();
    expect(document.paths['/api/health/ready']?.get).toBeTruthy();
  });

  it('publishes reusable response schemas', () => {
    expect(document.components?.schemas).toHaveProperty('HealthResponse');
    expect(document.components?.schemas).toHaveProperty('ReadinessResponse');
    expect(document.components?.schemas).toHaveProperty('ErrorEnvelope');
    expect(document.components?.schemas).toHaveProperty('Meta');
  });
});
