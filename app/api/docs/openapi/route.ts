import { readFile } from 'node:fs/promises';
import path from 'node:path';
import { AppError } from '@/lib/http/errors';
import { buildBaseHeaders } from '@/lib/http/headers';
import { defineRoute } from '@/lib/http/route';

export const dynamic = 'force-dynamic';

// Serves the generated OpenAPI document as YAML. Run `npm run openapi:generate`
// after changing a zod schema or route registration.
export const GET = defineRoute(async (_request, { requestId }) => {
  let yaml: string;

  try {
    yaml = await readFile(path.join(process.cwd(), 'docs', 'openapi.yaml'), 'utf8');
  } catch {
    throw new AppError('NOT_CONFIGURED', {
      message: 'OpenAPI document has not been generated yet.',
    });
  }

  const headers = buildBaseHeaders(requestId, {
    'Content-Type': 'application/yaml; charset=utf-8',
  });

  return new Response(yaml, { status: 200, headers });
});
