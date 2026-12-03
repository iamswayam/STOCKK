import { afterEach, describe, expect, it, vi } from 'vitest';

import { ApiError } from '@/shared/api/ApiError';
import { apiGet } from '@/shared/api/httpClient';

afterEach(() => vi.unstubAllGlobals());

describe('API client errors', () => {
  it('parses problem+json responses', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(
        async () =>
          new Response(
            JSON.stringify({
              title: 'Quote unavailable',
              detail: 'Provider timed out.',
              code: 'provider_timeout',
              request_id: 'req-123',
            }),
            { status: 503, headers: { 'content-type': 'application/problem+json' } },
          ),
      ),
    );
    await expect(apiGet('/api/test')).rejects.toMatchObject({
      kind: 'problem',
      title: 'Quote unavailable',
      detail: 'Provider timed out.',
      status: 503,
      code: 'provider_timeout',
      requestId: 'req-123',
    });
  });

  it('maps network failures to ApiError', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => Promise.reject(new TypeError('offline'))),
    );
    await expect(apiGet('/api/test')).rejects.toBeInstanceOf(ApiError);
    await expect(apiGet('/api/test')).rejects.toMatchObject({ kind: 'network', status: null });
  });
});
