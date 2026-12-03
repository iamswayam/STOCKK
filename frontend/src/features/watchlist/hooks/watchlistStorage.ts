import {
  getLocalStorage,
  safeRead,
  safeRemove,
  safeWrite,
  type StorageLike,
} from '@/shared/lib/storage';

export type Exchange = 'NSE' | 'BSE';

export interface WatchlistInstrument {
  exchange: Exchange;
  symbol: string;
}

export interface WatchlistState {
  items: WatchlistInstrument[];
  isExamples: boolean;
}

export type AddResult = 'added' | 'duplicate' | 'limit';

export const WATCHLIST_KEY = 'stockk.watchlist.v1';
export const MAX_WATCHLIST_ITEMS = 12;
export const EXAMPLE_WATCHLIST: WatchlistInstrument[] = [
  { exchange: 'NSE', symbol: 'RELIANCE' },
  { exchange: 'NSE', symbol: 'TCS' },
  { exchange: 'NSE', symbol: 'HDFCBANK' },
];

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

function parseInstrument(value: unknown): WatchlistInstrument | null {
  if (!isRecord(value)) return null;
  const { exchange, symbol } = value;
  if (
    (exchange !== 'NSE' && exchange !== 'BSE') ||
    typeof symbol !== 'string' ||
    !symbol ||
    symbol.trim() !== symbol ||
    /\s/.test(symbol)
  ) {
    return null;
  }
  return { exchange, symbol: symbol.toUpperCase() };
}

function uniqueItems(values: unknown[]): WatchlistInstrument[] | null {
  if (values.length > MAX_WATCHLIST_ITEMS) return null;
  const items: WatchlistInstrument[] = [];
  const keys = new Set<string>();
  for (const value of values) {
    const item = parseInstrument(value);
    if (!item) return null;
    const key = `${item.exchange}:${item.symbol}`;
    if (keys.has(key)) continue;
    keys.add(key);
    items.push(item);
    if (items.length === MAX_WATCHLIST_ITEMS) break;
  }
  return items;
}

function isExampleList(items: WatchlistInstrument[]): boolean {
  return (
    items.length === EXAMPLE_WATCHLIST.length &&
    items.every(
      (item, index) =>
        item.exchange === EXAMPLE_WATCHLIST[index]?.exchange &&
        item.symbol === EXAMPLE_WATCHLIST[index]?.symbol,
    )
  );
}

export function readWatchlist(storage: StorageLike | null = getLocalStorage()): WatchlistState {
  const raw = safeRead(storage, WATCHLIST_KEY);
  if (raw === null) return { items: [...EXAMPLE_WATCHLIST], isExamples: true };

  try {
    const parsed: unknown = JSON.parse(raw);
    if (Array.isArray(parsed)) {
      const items = uniqueItems(parsed);
      if (!items) throw new Error('Legacy watchlist data failed validation.');
      const state = { items, isExamples: false };
      writeWatchlist(state, storage);
      return state;
    }
    if (isRecord(parsed) && parsed.version === 1 && Array.isArray(parsed.items)) {
      const items = uniqueItems(parsed.items);
      if (!items) throw new Error('Saved watchlist data failed validation.');
      return {
        items,
        isExamples: parsed.examples === true && isExampleList(items),
      };
    }
  } catch {
    safeRemove(storage, WATCHLIST_KEY);
    return { items: [...EXAMPLE_WATCHLIST], isExamples: true };
  }

  safeRemove(storage, WATCHLIST_KEY);
  return { items: [...EXAMPLE_WATCHLIST], isExamples: true };
}

export function writeWatchlist(
  state: WatchlistState,
  storage: StorageLike | null = getLocalStorage(),
): boolean {
  return safeWrite(
    storage,
    WATCHLIST_KEY,
    JSON.stringify({ version: 1, items: state.items, examples: state.isExamples }),
  );
}

export function addWatchlistInstrument(
  current: WatchlistState,
  incoming: WatchlistInstrument,
): { result: AddResult; state: WatchlistState } {
  const instrument = parseInstrument(incoming);
  if (!instrument) return { result: 'duplicate', state: current };
  const key = `${instrument.exchange}:${instrument.symbol}`;
  if (current.items.some((item) => `${item.exchange}:${item.symbol}` === key)) {
    return { result: 'duplicate', state: current };
  }
  if (current.items.length >= MAX_WATCHLIST_ITEMS) {
    return { result: 'limit', state: current };
  }
  return {
    result: 'added',
    state: { items: [...current.items, instrument], isExamples: false },
  };
}

export function removeWatchlistInstrument(
  current: WatchlistState,
  instrument: WatchlistInstrument,
): WatchlistState {
  return {
    items: current.items.filter(
      (item) => item.exchange !== instrument.exchange || item.symbol !== instrument.symbol,
    ),
    isExamples: false,
  };
}
