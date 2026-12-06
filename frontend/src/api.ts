import type { InstrumentRef } from "./store";

export interface SearchResult extends InstrumentRef {
  name: string;
}

export interface HistoryBar {
  trading_date: string;
  open: string;
  high: string;
  low: string;
  close: string;
  volume: number;
}

export interface PriceHistory {
  bars: HistoryBar[];
}

export interface IndicatorValue {
  value: string | null;
  signal: string;
  evidence_id: string | null;
}

export interface TechnicalsResponse {
  symbol: string;
  exchange: string;
  trend: { sma20: IndicatorValue; sma50: IndicatorValue; sma200: IndicatorValue; price: IndicatorValue };
  momentum: {
    rsi14: IndicatorValue;
    macd: { line: IndicatorValue; signal: IndicatorValue; histogram: IndicatorValue };
  };
  volatility: {
    bollinger: {
      middle: IndicatorValue;
      upper: IndicatorValue;
      lower: IndicatorValue;
      percent_b: IndicatorValue;
    };
    atr14: IndicatorValue;
  };
  range: {
    high: IndicatorValue;
    low: IndicatorValue;
    pct_from_high: IndicatorValue;
    pct_from_low: IndicatorValue;
  };
  bars_used: number;
  as_of: string | null;
  from_cache: boolean;
  source_provider: string;
}

export interface FundamentalsResponse {
  as_of: string;
  market_cap: string | null;
  pe_ratio: string | null;
  pb_ratio: string | null;
  eps: string | null;
  roe: string | null;
  dividend_yield: string | null;
  debt_to_equity: string | null;
  revenue: string | null;
  net_income: string | null;
}

export interface NewsItem {
  title: string;
  url: string;
  publisher: string;
  published_at: string;
}

export interface NewsResponse {
  items: NewsItem[];
  configured?: boolean | null;
}

const CACHE_MS = 5 * 60 * 1000;
const responseCache = new Map<string, { expiresAt: number; value: unknown }>();

async function request<T>(path: string, signal?: AbortSignal, cache = false): Promise<T> {
  const cached = cache ? responseCache.get(path) : undefined;
  if (cached && cached.expiresAt > Date.now()) return cached.value as T;
  const response = await fetch(path, { signal });
  if (!response.ok) throw new Error(`Request failed (${response.status}).`);
  const value: unknown = await response.json();
  if (cache) responseCache.set(path, { expiresAt: Date.now() + CACHE_MS, value });
  return value as T;
}

export function searchInstruments(query: string, signal?: AbortSignal): Promise<SearchResult[]> {
  return request(`/api/v1/search?q=${encodeURIComponent(query)}&limit=10`, signal);
}

export function fetchHistory(
  instrument: InstrumentRef,
  rangeDays: number,
  signal?: AbortSignal,
): Promise<PriceHistory> {
  const end = todayInIST();
  const endDate = new Date(`${end}T00:00:00Z`);
  endDate.setUTCDate(endDate.getUTCDate() - rangeDays);
  const start = endDate.toISOString().slice(0, 10);
  const path = `/api/v1/instruments/${instrument.exchange}/${encodeURIComponent(instrument.symbol)}/history?start=${start}&end=${end}`;
  return request(path, signal, true);
}

export async function fetchTechnicals(
  instrument: InstrumentRef,
  signal?: AbortSignal,
): Promise<TechnicalsResponse> {
  const path = `/api/v1/instruments/${instrument.exchange}/${encodeURIComponent(instrument.symbol)}/technicals`;
  const data: unknown = await request(path, signal, true);
  const parsed = parseTechnicalsResponse(data);
  if (!parsed) throw new Error("Technicals response was invalid.");
  return parsed;
}

export function parseTechnicalsResponse(data: unknown): TechnicalsResponse | null {
  if (!isTechnicalsResponse(data)) return null;
  return data;
}

function isTechnicalsResponse(data: unknown): data is TechnicalsResponse {
  if (!isRecord(data) ||
      typeof data.symbol !== "string" ||
      typeof data.exchange !== "string" ||
      typeof data.bars_used !== "number" ||
      typeof data.from_cache !== "boolean" ||
      typeof data.source_provider !== "string" ||
      !(data.as_of === null || typeof data.as_of === "string")) return false;
  const trend = data.trend;
  const momentum = data.momentum;
  const volatility = data.volatility;
  const range = data.range;
  if (!isRecord(trend) || !isRecord(momentum) || !isRecord(momentum.macd) ||
      !isRecord(volatility) || !isRecord(volatility.bollinger) || !isRecord(range)) return false;
  const indicators = [
    trend.sma20, trend.sma50, trend.sma200, trend.price,
    momentum.rsi14, momentum.macd.line, momentum.macd.signal, momentum.macd.histogram,
    volatility.bollinger.middle, volatility.bollinger.upper, volatility.bollinger.lower,
    volatility.bollinger.percent_b, volatility.atr14,
    range.high, range.low, range.pct_from_high, range.pct_from_low,
  ];
  return indicators.every(isIndicatorValue);
}

export function fetchFundamentals(
  instrument: InstrumentRef,
  signal?: AbortSignal,
): Promise<FundamentalsResponse> {
  const path = `/api/v1/instruments/${instrument.exchange}/${encodeURIComponent(instrument.symbol)}/fundamentals`;
  return request(path, signal, true);
}

export function fetchInstrumentNews(
  instrument: InstrumentRef,
  signal?: AbortSignal,
): Promise<NewsResponse> {
  const path = `/api/v1/instruments/${instrument.exchange}/${encodeURIComponent(instrument.symbol)}/news?limit=10`;
  return request(path, signal, true);
}

export function fetchMarketNews(signal?: AbortSignal): Promise<NewsResponse> {
  return request("/api/v1/news?limit=15", signal, true);
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

function isIndicatorValue(value: unknown): value is IndicatorValue {
  return isRecord(value) &&
    (value.value === null || typeof value.value === "string") &&
    typeof value.signal === "string" &&
    (value.evidence_id === null || typeof value.evidence_id === "string");
}

function todayInIST(): string {
  const parts = new Intl.DateTimeFormat("en-CA", {
    timeZone: "Asia/Kolkata",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).formatToParts(new Date());
  const part = (type: string) => parts.find((value) => value.type === type)?.value ?? "";
  return `${part("year")}-${part("month")}-${part("day")}`;
}
