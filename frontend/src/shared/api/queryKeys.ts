export const queryKeys = {
  quotes: () => ['quote'] as const,
  quote: (exchange: string, symbol: string) => ['quote', exchange, symbol] as const,
  marketNews: () => ['market-news'] as const,
};
