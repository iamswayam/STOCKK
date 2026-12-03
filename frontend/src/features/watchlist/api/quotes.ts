import { apiGet } from '@/shared/api/httpClient';
import { runQuoteRequest } from '@/shared/api/concurrency';
import type { components } from '@/shared/api/schema';
import type { WatchlistInstrument } from '../hooks/watchlistStorage';

export type QuoteResponse = components['schemas']['QuoteResponse'];

export function getQuote(
  instrument: WatchlistInstrument,
  signal?: AbortSignal,
): Promise<QuoteResponse> {
  const path = `/api/v1/instruments/${encodeURIComponent(instrument.exchange)}/${encodeURIComponent(instrument.symbol)}/quote`;
  return runQuoteRequest(() => apiGet<QuoteResponse>(path, signal));
}
