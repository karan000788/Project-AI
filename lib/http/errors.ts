/**
 * Stable API error codes. The frontend switches on these codes, never on the
 * English message, so codes must not be renamed without a version bump.
 */
export const ERROR_CODES = [
  'VALIDATION',
  'UNAUTHENTICATED',
  'FORBIDDEN',
  'NOT_FOUND',
  'CONFLICT',
  'SLOT_UNAVAILABLE',
  'HOLD_EXPIRED',
  'INVALID_TRANSITION',
  'POLICY_VIOLATION',
  'RATE_LIMITED',
  'PAYMENT_ERROR',
  'NOT_CONFIGURED',
  // The prompt's list has no code for unexpected server failures. INTERNAL is
  // used for HTTP 500 and is recorded in docs/DECISIONS.md.
  'INTERNAL',
] as const;

export type ErrorCode = (typeof ERROR_CODES)[number];

export const ERROR_STATUS: Record<ErrorCode, number> = {
  VALIDATION: 400,
  UNAUTHENTICATED: 401,
  FORBIDDEN: 403,
  NOT_FOUND: 404,
  CONFLICT: 409,
  SLOT_UNAVAILABLE: 409,
  HOLD_EXPIRED: 410,
  INVALID_TRANSITION: 409,
  POLICY_VIOLATION: 422,
  RATE_LIMITED: 429,
  PAYMENT_ERROR: 402,
  NOT_CONFIGURED: 503,
  INTERNAL: 500,
};

export const ERROR_MESSAGES: Record<ErrorCode, string> = {
  VALIDATION: 'The request is invalid.',
  UNAUTHENTICATED: 'Authentication is required.',
  FORBIDDEN: 'You do not have permission to perform this action.',
  NOT_FOUND: 'The requested resource was not found.',
  CONFLICT: 'The request conflicts with the current state of the resource.',
  SLOT_UNAVAILABLE: 'The selected slot is no longer available.',
  HOLD_EXPIRED: 'The booking hold has expired.',
  INVALID_TRANSITION: 'This booking status change is not allowed.',
  POLICY_VIOLATION: 'The request violates the business policy.',
  RATE_LIMITED: 'Too many requests. Please try again later.',
  PAYMENT_ERROR: 'The payment could not be processed.',
  NOT_CONFIGURED: 'This feature is not configured on the server.',
  INTERNAL: 'An unexpected error occurred.',
};

/** Details are always JSON-safe and must never contain secrets or raw user input. */
export type ErrorDetails = Record<string, unknown> | unknown[] | null;

export interface AppErrorOptions {
  /** Overrides the default English message. Keep it short and safe to show. */
  message?: string;
  details?: ErrorDetails;
  /** Use only for HTTP overrides of an existing code, for example 503 readiness. */
  status?: number;
  cause?: unknown;
}

export class AppError extends Error {
  readonly code: ErrorCode;
  readonly status: number;
  readonly details: ErrorDetails;

  constructor(code: ErrorCode, options: AppErrorOptions = {}) {
    super(options.message ?? ERROR_MESSAGES[code], { cause: options.cause });
    this.name = 'AppError';
    this.code = code;
    this.status = options.status ?? ERROR_STATUS[code];
    this.details = options.details ?? null;
  }
}

export function isAppError(value: unknown): value is AppError {
  return value instanceof AppError;
}
