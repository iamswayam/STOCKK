import { apiGet } from '@/shared/api/httpClient';
import type { components } from '@/shared/api/schema';

export type NewsResponse = components['schemas']['NewsResponse'];

export function getMarketNews(signal?: AbortSignal): Promise<NewsResponse> {
  return apiGet<NewsResponse>('/api/v1/news?limit=10', signal);
}
