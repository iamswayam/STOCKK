export type Exchange = "NSE" | "BSE";

export interface InstrumentRef {
  exchange: Exchange;
  symbol: string;
  name?: string;
}

export const WATCHLIST_KEY = "stockk.watchlist.v1";
export const MAX_WATCHLIST = 20;

export const DEFAULT_WATCHLIST: InstrumentRef[] = [
  { exchange: "NSE", symbol: "RELIANCE", name: "Reliance Industries" },
  { exchange: "NSE", symbol: "TCS", name: "Tata Consultancy Services" },
  { exchange: "NSE", symbol: "HDFCBANK", name: "HDFC Bank" },
  { exchange: "NSE", symbol: "INFY", name: "Infosys" },
  { exchange: "NSE", symbol: "ICICIBANK", name: "ICICI Bank" },
  { exchange: "NSE", symbol: "SBIN", name: "State Bank of India" },
];

export interface StorageLike {
  getItem(key: string): string | null;
  setItem(key: string, value: string): void;
}

export function readWatchlist(storage?: StorageLike): InstrumentRef[] {
  try {
    const raw = storage?.getItem(WATCHLIST_KEY);
    if (!raw) return DEFAULT_WATCHLIST.map((item) => ({ ...item }));
    const parsed: unknown = JSON.parse(raw);
    if (!Array.isArray(parsed)) return DEFAULT_WATCHLIST.map((item) => ({ ...item }));
    const valid = parsed.filter(isInstrument).slice(0, MAX_WATCHLIST);
    return valid.length ? valid : DEFAULT_WATCHLIST.map((item) => ({ ...item }));
  } catch {
    return DEFAULT_WATCHLIST.map((item) => ({ ...item }));
  }
}

export function addInstrument(
  watchlist: InstrumentRef[],
  instrument: InstrumentRef,
): InstrumentRef[] {
  if (watchlist.some((item) => keyOf(item) === keyOf(instrument))) return watchlist;
  if (watchlist.length >= MAX_WATCHLIST) return watchlist;
  return [...watchlist, instrument];
}

export function removeInstrument(watchlist: InstrumentRef[], key: string): InstrumentRef[] {
  return watchlist.filter((item) => keyOf(item) !== key);
}

export function keyOf(instrument: InstrumentRef): string {
  return `${instrument.exchange}:${instrument.symbol.toUpperCase()}`;
}

function isInstrument(value: unknown): value is InstrumentRef {
  if (!value || typeof value !== "object") return false;
  const item = value as Record<string, unknown>;
  return (
    (item.exchange === "NSE" || item.exchange === "BSE") &&
    typeof item.symbol === "string" &&
    /^[A-Z0-9._&-]{1,30}$/i.test(item.symbol) &&
    (item.name === undefined || typeof item.name === "string")
  );
}
