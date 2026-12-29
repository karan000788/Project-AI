import './zod-openapi';
import { z } from 'zod';
import { ERROR_CODES, type ErrorCode, type ErrorDetails } from './errors';
import { buildBaseHeaders, JSON_CONTENT_TYPE } from './headers';

export const ErrorCodeSchema = z.enum(ERROR_CODES);

export const ErrorDetailsSchema = z
  .union([z.record(z.string(), z.unknown()), z.array(z.unknown())])
  .nullable();

export const ErrorInfoSchema = z
  .object({
    code: ErrorCodeSchema,
    message: z.string().min(1),
    details: ErrorDetailsSchema,
    request_id: z.string().min(1),
  })
  .strict();

export const ErrorEnvelopeSchema = z.object({ error: ErrorInfoSchema }).strict();

export const MetaSchema = z
  .object({
    request_id: z.string().min(1),
    page: z.number().int().positive().optional(),
    page_size: z.number().int().min(1).max(100).optional(),
    total: z.number().int().nonnegative().optional(),
    server_time: z.iso.datetime().optional(),
  })
  .strict();

export type ApiMeta = z.infer<typeof MetaSchema>;
export type ErrorEnvelope = z.infer<typeof ErrorEnvelopeSchema>;

/** Builds a success envelope schema so data and meta are documented together. */
export function successEnvelopeSchema<T extends z.ZodType>(dataSchema: T) {
  return z.object({ data: dataSchema, meta: MetaSchema }).strict();
}

export interface SuccessOptions {
  status?: number;
  meta?: Omit<Partial<ApiMeta>, 'request_id'>;
  headers?: HeadersInit;
}

export function successResponse<T>(
  data: T,
  requestId: string,
  options: SuccessOptions = {},
): Response {
  const headers = buildBaseHeaders(requestId, options.headers);
  headers.set('Content-Type', JSON_CONTENT_TYPE);

  return new Response(JSON.stringify({ data, meta: { request_id: requestId, ...options.meta } }), {
    status: options.status ?? 200,
    headers,
  });
}

export interface ErrorResponseOptions {
  status: number;
  code: ErrorCode;
  message: string;
  details?: ErrorDetails;
  headers?: HeadersInit;
}

export function errorResponse(requestId: string, options: ErrorResponseOptions): Response {
  const headers = buildBaseHeaders(requestId, options.headers);
  headers.set('Content-Type', JSON_CONTENT_TYPE);

  const body: ErrorEnvelope = {
    error: {
      code: options.code,
      message: options.message,
      details: options.details ?? null,
      request_id: requestId,
    },
  };

  return new Response(JSON.stringify(body), { status: options.status, headers });
}
