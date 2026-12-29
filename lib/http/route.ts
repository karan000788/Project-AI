import type { NextRequest } from 'next/server';
import { ZodError } from 'zod';
import { AppError, isAppError, type ErrorDetails } from './errors';
import { errorResponse } from './envelope';
import { buildBaseHeaders } from './headers';

export type RouteParams = Record<string, string | string[]>;

export interface RouteContext<TParams extends RouteParams = Record<string, never>> {
  params: Promise<TParams>;
}

export interface HandlerContext<TParams extends RouteParams = Record<string, never>> {
  requestId: string;
  params: TParams;
}

type RouteHandler<TParams extends RouteParams> = (
  request: NextRequest,
  context: HandlerContext<TParams>,
) => Promise<Response> | Response;

/**
 * Wraps an App Router route handler so every response:
 * - has a server-generated X-Request-Id,
 * - uses the JSON error envelope on thrown errors,
 * - never exposes stack traces or raw exception messages.
 *
 * Route handlers stay thin: they validate input and call lib/core functions.
 */
export function defineRoute<TParams extends RouteParams = Record<string, never>>(
  handler: RouteHandler<TParams>,
) {
  return async (request: NextRequest, routeContext?: RouteContext<TParams>): Promise<Response> => {
    const requestId = crypto.randomUUID();

    try {
      const params = routeContext ? await routeContext.params : ({} as TParams);
      const response = await handler(request, { requestId, params });
      return ensureRequestHeaders(response, requestId);
    } catch (error) {
      return handleRouteError(error, requestId);
    }
  };
}

function ensureRequestHeaders(response: Response, requestId: string): Response {
  const headers = new Headers(response.headers);
  const baseHeaders = buildBaseHeaders(requestId);

  // Keep headers set by the handler (for example Content-Type or Set-Cookie),
  // but add anything that is missing from the base set.
  for (const [name, value] of baseHeaders) {
    if (!headers.has(name)) {
      headers.set(name, value);
    }
  }

  return new Response(response.body, {
    status: response.status,
    statusText: response.statusText,
    headers,
  });
}

function handleRouteError(error: unknown, requestId: string): Response {
  if (error instanceof ZodError) {
    return errorResponse(requestId, {
      status: 400,
      code: 'VALIDATION',
      message: 'The request is invalid.',
      details: {
        issues: error.issues.map((issue) => ({
          path: issue.path.map(String),
          code: issue.code,
          message: issue.message,
        })),
      },
    });
  }

  if (isAppError(error)) {
    if (error.status >= 500) {
      logServerError(requestId, error);
    }
    return errorResponse(requestId, {
      status: error.status,
      code: error.code,
      message: error.message,
      details: error.details,
    });
  }

  logServerError(requestId, error);
  return errorResponse(requestId, {
    status: 500,
    code: 'INTERNAL',
    message: 'An unexpected error occurred.',
  });
}

/**
 * Structured server log for unexpected failures. Only the error name is
 * logged: messages from drivers or libraries may contain SQL fragments,
 * connection strings or user data.
 */
function logServerError(requestId: string, error: unknown): void {
  const errorName = error instanceof Error ? error.name : typeof error;
  console.error(
    JSON.stringify({
      level: 'error',
      event: 'request_failed',
      request_id: requestId,
      error_name: errorName,
    }),
  );
}

/** Small helper used by tests and routes that need a default error code. */
export function invalidRequest(details: ErrorDetails): AppError {
  return new AppError('VALIDATION', { details });
}
