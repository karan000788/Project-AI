import './zod-openapi';
import { z } from 'zod';
import { MetaSchema, successEnvelopeSchema } from './envelope';

export const HealthDataSchema = z
  .object({
    status: z.literal('ok'),
    service: z.string().min(1),
    version: z.string().min(1),
    environment: z.enum(['development', 'test', 'production']),
    timestamp: z.iso.datetime(),
    uptime_seconds: z.number().int().nonnegative(),
  })
  .strict();

export const HealthResponseSchema = successEnvelopeSchema(HealthDataSchema);

export const ReadinessDataSchema = z
  .object({
    status: z.literal('ready'),
    checks: z
      .object({
        database: z.literal('ok'),
      })
      .strict(),
    database_latency_ms: z.number().int().nonnegative(),
    timestamp: z.iso.datetime(),
  })
  .strict();

export const ReadinessResponseSchema = successEnvelopeSchema(ReadinessDataSchema);

/** Shape shared by both health endpoints so callers parse a single meta type. */
export const HealthMetaSchema = MetaSchema;

export type HealthData = z.infer<typeof HealthDataSchema>;
export type ReadinessData = z.infer<typeof ReadinessDataSchema>;
