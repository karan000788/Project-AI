/** Baseline security headers from the security blueprint (E17). */
export const SECURITY_HEADERS: ReadonlyArray<readonly [string, string]> = [
  ['Strict-Transport-Security', 'max-age=31536000; includeSubDomains'],
  ['X-Content-Type-Options', 'nosniff'],
  ['Referrer-Policy', 'no-referrer'],
  ['X-Frame-Options', 'DENY'],
  ['Permissions-Policy', 'camera=(), microphone=(), geolocation=()'],
];

export const JSON_CONTENT_TYPE = 'application/json; charset=utf-8';

/**
 * Builds the headers every API response must carry. No-store is used because
 * most API payloads are either private or time-sensitive (availability, holds).
 */
export function buildBaseHeaders(requestId: string, extra?: HeadersInit): Headers {
  const headers = new Headers(extra);

  for (const [name, value] of SECURITY_HEADERS) {
    headers.set(name, value);
  }
  headers.set('X-Request-Id', requestId);
  headers.set('Cache-Control', 'no-store');

  return headers;
}

/** Adds an X-Request-Id to a response that was produced outside the route wrapper. */
export function withRequestId(response: Response, requestId: string): Response {
  const headers = new Headers(response.headers);
  headers.set('X-Request-Id', requestId);
  return new Response(response.body, {
    status: response.status,
    statusText: response.statusText,
    headers,
  });
}
