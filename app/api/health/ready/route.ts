import { checkDatabase } from '@/lib/db/client';
import { errorResponse, successResponse } from '@/lib/http/envelope';
import type { ReadinessData } from '@/lib/http/health';
import { defineRoute } from '@/lib/http/route';

export const dynamic = 'force-dynamic';

// GET /api/health/ready checks PostgreSQL. A failure returns a generic 503
// envelope; driver errors stay in server logs and never reach the client.
export const GET = defineRoute(async (_request, { requestId }) => {
  const database = await checkDatabase();

  if (!database.ok) {
    return errorResponse(requestId, {
      status: 503,
      code: 'NOT_CONFIGURED',
      message: 'The service is not ready.',
      details: { checks: { database: 'unavailable' } },
    });
  }

  const data: ReadinessData = {
    status: 'ready',
    checks: { database: 'ok' },
    database_latency_ms: database.latency_ms,
    timestamp: new Date().toISOString(),
  };

  return successResponse(data, requestId);
});
