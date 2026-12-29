import '../zod-openapi';
import { OpenAPIRegistry, OpenApiGeneratorV31 } from '@asteasolutions/zod-to-openapi';
import { z } from 'zod';
import { ErrorEnvelopeSchema, MetaSchema } from '../envelope';
import { HealthResponseSchema, ReadinessResponseSchema } from '../health';

const registry = new OpenAPIRegistry();

registry.register('Meta', MetaSchema);
registry.register('ErrorEnvelope', ErrorEnvelopeSchema);
registry.register('HealthResponse', HealthResponseSchema);
registry.register('ReadinessResponse', ReadinessResponseSchema);

const jsonContent = (schema: z.ZodType) => ({
  'application/json': { schema },
});

registry.registerPath({
  method: 'get',
  path: '/api/health',
  operationId: 'getHealth',
  tags: ['System'],
  summary: 'Liveness check',
  description: 'Returns 200 while the API process is running. Does not touch the database.',
  responses: {
    200: {
      description: 'The API process is alive.',
      content: jsonContent(HealthResponseSchema),
    },
  },
});

registry.registerPath({
  method: 'get',
  path: '/api/health/ready',
  operationId: 'getReadiness',
  tags: ['System'],
  summary: 'Readiness check',
  description: 'Checks that the API can reach PostgreSQL.',
  responses: {
    200: {
      description: 'The API is ready to serve traffic.',
      content: jsonContent(ReadinessResponseSchema),
    },
    503: {
      description: 'The API is running but a dependency is not ready.',
      content: jsonContent(ErrorEnvelopeSchema),
    },
  },
});

const generator = new OpenApiGeneratorV31(registry.definitions);

export function buildOpenApiDocument() {
  return generator.generateDocument({
    openapi: '3.1.0',
    info: {
      title: 'BookAnything API',
      version: '0.1.0',
      description:
        'Backend API for BookAnything. This file is generated from the same zod schemas used at runtime. Phase 0 contains only system endpoints.',
    },
    servers: [{ url: '/', description: 'Current deployment' }],
    tags: [
      {
        name: 'System',
        description: 'Health and readiness endpoints.',
      },
    ],
  });
}

// Kept for later phases that will register more schemas on the same registry.
export { registry };
