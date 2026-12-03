import { describe, expect, it } from 'vitest';

import {
  addWatchlistInstrument,
  MAX_WATCHLIST_ITEMS,
  readWatchlist,
  removeWatchlistInstrument,
  WATCHLIST_KEY,
} from '@/features/watchlist/hooks/watchlistStorage';

describe('watchlist storage', () => {
  it('defaults safely and resets corrupt data', () => {
    expect(readWatchlist(null).isExamples).toBe(true);
    window.localStorage.setItem(WATCHLIST_KEY, '{bad');
    expect(readWatchlist(window.localStorage).isExamples).toBe(true);
    expect(window.localStorage.getItem(WATCHLIST_KEY)).toBeNull();
  });

  it('adds and removes symbols while enforcing the twelve-symbol cap', () => {
    const state = readWatchlist(null);
    const added = addWatchlistInstrument(state, { exchange: 'BSE', symbol: 'ITC' });
    expect(added.result).toBe('added');
    expect(
      removeWatchlistInstrument(added.state, { exchange: 'BSE', symbol: 'ITC' }).items,
    ).toHaveLength(3);

    const full = {
      items: Array.from({ length: MAX_WATCHLIST_ITEMS }, (_, index) => ({
        exchange: 'NSE' as const,
        symbol: `S${index}`,
      })),
      isExamples: false,
    };
    expect(addWatchlistInstrument(full, { exchange: 'NSE', symbol: 'NEW' }).result).toBe('limit');
  });
});
