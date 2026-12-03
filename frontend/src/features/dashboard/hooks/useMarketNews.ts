import { useQuery } from '@tanstack/react-query';

import { queryKeys } from '@/shared/api/queryKeys';
import { getMarketNews } from '../api/news';

export function useMarketNews() {
  return useQuery({
    queryKey: queryKeys.marketNews(),
    queryFn: ({ signal }) => getMarketNews(signal),
    staleTime: 15 * 60_000,
  });
}
