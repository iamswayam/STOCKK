import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { useState, type ReactNode } from 'react';
import * as TooltipPrimitive from '@radix-ui/react-tooltip';

import { WatchlistProvider } from '@/features/watchlist';
import { ThemeProvider } from '@/shared/theme/ThemeProvider';
import { ApiError } from '@/shared/api/ApiError';

function createQueryClient() {
  return new QueryClient({
    defaultOptions: {
      queries: {
        staleTime: 60_000,
        gcTime: 10 * 60_000,
        refetchOnWindowFocus: false,
        refetchOnReconnect: false,
        retry: (failureCount, error) =>
          failureCount < 1 &&
          error instanceof ApiError &&
          (error.kind === 'network' || (error.status !== null && error.status >= 500)),
        retryDelay: (attemptIndex) => Math.min(750 * 2 ** attemptIndex, 4_000),
      },
    },
  });
}

export function AppProviders({ children }: { children: ReactNode }) {
  const [queryClient] = useState(createQueryClient);
  return (
    <ThemeProvider>
      <QueryClientProvider client={queryClient}>
        <WatchlistProvider>
          <TooltipPrimitive.Provider delayDuration={350}>{children}</TooltipPrimitive.Provider>
        </WatchlistProvider>
      </QueryClientProvider>
    </ThemeProvider>
  );
}
