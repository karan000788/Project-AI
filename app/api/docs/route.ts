import { buildBaseHeaders } from '@/lib/http/headers';
import { defineRoute } from '@/lib/http/route';

export const dynamic = 'force-dynamic';

// The only HTML page in this backend is the API documentation (PART A2).
// Scalar is loaded from a CDN; the OpenAPI file itself is served locally.
const docsHtml = `<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <meta name="robots" content="noindex, nofollow" />
    <title>BookAnything API Reference</title>
  </head>
  <body>
    <div id="app"></div>
    <script id="api-reference" data-url="/api/docs/openapi"></script>
    <script src="https://cdn.jsdelivr.net/npm/@scalar/api-reference"></script>
  </body>
</html>
`;

export const GET = defineRoute(async (_request, { requestId }) => {
  const headers = buildBaseHeaders(requestId, {
    'Content-Type': 'text/html; charset=utf-8',
  });

  return new Response(docsHtml, { status: 200, headers });
});
