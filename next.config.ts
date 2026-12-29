import type { NextConfig } from 'next';

// Baseline headers from the security blueprint (E17). CORS is handled per
// request in the API wrapper from Phase 1 onward.
const baselineSecurityHeaders = [
  { key: 'Strict-Transport-Security', value: 'max-age=31536000; includeSubDomains' },
  { key: 'X-Content-Type-Options', value: 'nosniff' },
  { key: 'Referrer-Policy', value: 'no-referrer' },
  { key: 'X-Frame-Options', value: 'DENY' },
  { key: 'Permissions-Policy', value: 'camera=(), microphone=(), geolocation=()' },
];

const nextConfig: NextConfig = {
  poweredByHeader: false,
  reactStrictMode: true,
  // The OpenAPI route reads docs/openapi.yaml from disk at runtime.
  outputFileTracingIncludes: {
    '/api/docs/openapi': ['./docs/openapi.yaml'],
  },
  async headers() {
    return [
      {
        source: '/(.*)',
        headers: baselineSecurityHeaders,
      },
    ];
  },
};

export default nextConfig;
