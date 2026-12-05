import type { HistoryBar } from "./api";
import type { Tick } from "./stream";

export interface Candle {
  time: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
}

export function mapHistoryRows(rows: readonly HistoryBar[]): Candle[] {
  return rows.flatMap((row) => {
    const candle = {
      time: row.trading_date,
      open: Number(row.open),
      high: Number(row.high),
      low: Number(row.low),
      close: Number(row.close),
      volume: row.volume,
    };
    if (
      !/^\d{4}-\d{2}-\d{2}$/.test(candle.time) ||
      ![candle.open, candle.high, candle.low, candle.close, candle.volume].every(Number.isFinite) ||
      !Number.isSafeInteger(candle.volume) ||
      candle.volume < 0
    ) {
      return [];
    }
    return [candle];
  });
}

export function istDate(timestamp: string): string | null {
  const date = new Date(timestamp);
  if (Number.isNaN(date.getTime())) return null;
  const parts = new Intl.DateTimeFormat("en-CA", {
    timeZone: "Asia/Kolkata",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).formatToParts(date);
  const part = (type: string) => parts.find((value) => value.type === type)?.value ?? "";
  const year = part("year");
  const month = part("month");
  const day = part("day");
  return year && month && day ? `${year}-${month}-${day}` : null;
}

export function mergeLiveTick(candles: Candle[], tick: Tick): Candle[] {
  if (tick.source !== "kotak-neo" || tick.delayed) return candles;
  const time = istDate(tick.as_of);
  const open = Number(tick.open);
  const high = Number(tick.high);
  const low = Number(tick.low);
  const close = Number(tick.price);
  const volume = tick.volume;
  if (
    time === null ||
    ![open, high, low, close, volume].every(Number.isFinite) ||
    !Number.isSafeInteger(volume) ||
    volume < 0
  ) {
    return candles;
  }

  const last = candles.at(-1);
  if (last?.time === time) {
    return [
      ...candles.slice(0, -1),
      {
        ...last,
        high: Math.max(last.high, high, close),
        low: Math.min(last.low, low, close),
        close,
        volume,
      },
    ];
  }
  if (last && last.time > time) return candles;
  return [...candles, { time, open, high: Math.max(high, close), low: Math.min(low, close), close, volume }];
}
