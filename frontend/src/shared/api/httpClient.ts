import { ApiError } from './ApiError';

export async function apiGet<T>(path: string, signal?: AbortSignal): Promise<T> {
  let response: Response;
  try {
    response = await fetch(path, {
      method: 'GET',
      headers: { Accept: 'application/json, application/problem+json' },
      signal: signal ?? null,
    });
  } catch (error) {
    if (error instanceof DOMException && error.name === 'AbortError') throw error;
    throw ApiError.network();
  }

  if (!response.ok) {
    let problem: unknown = null;
    if (response.headers.get('content-type')?.includes('application/problem+json')) {
      try {
        problem = await response.json();
      } catch {
        problem = null;
      }
    }
    throw ApiError.fromResponse(response, problem);
  }

  try {
    return (await response.json()) as T;
  } catch {
    throw new ApiError({
      kind: 'problem',
      title: 'Invalid response',
      detail: 'The local service returned an unreadable response.',
      status: response.status,
    });
  }
}
