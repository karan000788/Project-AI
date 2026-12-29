import { APP_NAME, APP_VERSION } from '@/lib/app-info';
import { successResponse } from '@/lib/http/envelope';
import type { HealthData } from '@/lib/http/health';
import { defineRoute } from '@/lib/http/route';

export const dynamic = 'force-dynamic';

// GET /api/health is a liveness probe. It stays fast and never calls external
// services, so it is safe for load balancers and uptime monitors.
export const GET = defineRoute(async (_request, { requestId }) => {
  const environment = process.env.NODE_ENV ?? 'development';
  const data: HealthData = {
    status: 'ok',
    service: APP_NAME,
    version: APP_VERSION,
    environment:
      environment === 'production' || environment === 'test' ? environment : 'development',
    timestamp: new Date().toISOString(),
    uptime_seconds: Math.floor(process.uptime()),
  };

  return successResponse(data, requestId);
});
