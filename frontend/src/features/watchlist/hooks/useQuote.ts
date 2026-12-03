import { useQuery } from '@tanstack/react-query';

import { queryKeys } from '@/shared/api/queryKeys';
import { getQuote } from '../api/quotes';
import type { WatchlistInstrument } from './watchlistStorage';

export function useQuote(instrument: WatchlistInstrument) {
  return useQuery({
    queryKey: queryKeys.quote(instrument.exchange, instrument.symbol),
    queryFn: ({ signal }) => getQuote(instrument, signal),
  });
}
