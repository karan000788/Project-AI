import { AppError } from '@/lib/http/errors';
import { defineRoute } from '@/lib/http/route';

// Unmatched /api/* requests must still speak the JSON error envelope.
const notFound = defineRoute<{ notFound: string[] }>(async () => {
  throw new AppError('NOT_FOUND', {
    message: 'The requested endpoint was not found.',
  });
});

export const GET = notFound;
export const POST = notFound;
export const PUT = notFound;
export const PATCH = notFound;
export const DELETE = notFound;
export const OPTIONS = notFound;
