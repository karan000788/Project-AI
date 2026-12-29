import path from 'node:path';
import { defineConfig } from 'vitest/config';

export default defineConfig({
  test: {
    environment: 'node',
    include: ['tests/**/*.test.ts'],
    // Database suites share one test database, so files must not race each other.
    fileParallelism: false,
    testTimeout: 30_000,
  },
  resolve: {
    alias: {
      '@': path.resolve(process.cwd()),
      // The real package throws outside Next's react-server condition. Unit
      // tests import route handlers directly, so replace it with an empty file.
      'server-only': path.resolve(process.cwd(), 'tests/helpers/empty-server-only.ts'),
    },
  },
});
