import type { InstrumentRef } from "./store";

export interface SearchResult extends InstrumentRef {
  name: string;
}

export interface HistoryBar {
  trading_date: string;
  close: string;
}

export interface PriceHistory {
  bars: HistoryBar[];
}

async function request<T>(path: string, signal?: AbortSignal): Promise<T> {
  const response = await fetch(path, { signal });
  if (!response.ok) throw new Error(`Request failed (${response.status}).`);
  return (await response.json()) as T;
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
  return request(path, signal);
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
