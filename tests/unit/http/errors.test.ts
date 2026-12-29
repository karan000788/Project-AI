import { describe, expect, it } from 'vitest';
import { AppError, ERROR_CODES, ERROR_MESSAGES, ERROR_STATUS, isAppError } from '@/lib/http/errors';

describe('AppError', () => {
  it('maps every documented error code to a status and default message', () => {
    for (const code of ERROR_CODES) {
      const error = new AppError(code);
      expect(error.code).toBe(code);
      expect(error.status).toBe(ERROR_STATUS[code]);
      expect(error.message).toBe(ERROR_MESSAGES[code]);
      expect(error.details).toBeNull();
      expect(isAppError(error)).toBe(true);
    }
  });

  it('uses the expected HTTP statuses for the main booking errors', () => {
    expect(new AppError('SLOT_UNAVAILABLE').status).toBe(409);
    expect(new AppError('HOLD_EXPIRED').status).toBe(410);
    expect(new AppError('RATE_LIMITED').status).toBe(429);
    expect(new AppError('NOT_CONFIGURED').status).toBe(503);
    expect(new AppError('INTERNAL').status).toBe(500);
  });

  it('allows a safe custom message, details and status override', () => {
    const error = new AppError('NOT_CONFIGURED', {
      message: 'The service is not ready.',
      details: { checks: { database: 'unavailable' } },
      status: 503,
    });

    expect(error.message).toBe('The service is not ready.');
    expect(error.details).toEqual({ checks: { database: 'unavailable' } });
    expect(error.status).toBe(503);
  });

  it('does not treat plain objects as AppError', () => {
    expect(isAppError({ code: 'VALIDATION' })).toBe(false);
    expect(isAppError(new Error('boom'))).toBe(false);
  });
});
