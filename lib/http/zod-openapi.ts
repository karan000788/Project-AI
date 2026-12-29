/**
 * Adds `.openapi(...)` to zod schemas. It must be imported before any schema
 * is created (zod v4 schemas do not inherit methods added later), so schema
 * modules import this file first.
 */
import { extendZodWithOpenApi } from '@asteasolutions/zod-to-openapi';
import { z } from 'zod';

extendZodWithOpenApi(z);
