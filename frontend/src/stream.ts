import type { Exchange } from "./store";

export interface Tick {
  exchange: Exchange;
  symbol: string;
  price: string;
  previous_close: string;
  open: string;
  high: string;
  low: string;
  change: string;
  change_percent: string;
  volume: number;
  as_of: string;
  source: string;
  delayed: boolean;
}

export interface StreamStatus {
  mode: "live" | "fallback" | "off";
  state: "connecting" | "connected" | "failed";
}

export function parseTickEvent(payload: string): Tick | null {
  try {
    const data: unknown = JSON.parse(payload);
    if (!data || typeof data !== "object") return null;
    const tick = data as Record<string, unknown>;
    if (
      (tick.exchange !== "NSE" && tick.exchange !== "BSE") ||
      typeof tick.symbol !== "string" ||
      typeof tick.price !== "string" ||
      typeof tick.previous_close !== "string" ||
      typeof tick.open !== "string" ||
      typeof tick.high !== "string" ||
      typeof tick.low !== "string" ||
      typeof tick.change !== "string" ||
      typeof tick.change_percent !== "string" ||
      typeof tick.volume !== "number" ||
      typeof tick.as_of !== "string" ||
      typeof tick.source !== "string" ||
      typeof tick.delayed !== "boolean"
    ) {
      return null;
    }
    return tick as unknown as Tick;
  } catch {
    return null;
  }
}

export function parseStatusEvent(payload: string): StreamStatus | null {
  try {
    const value: unknown = JSON.parse(payload);
    if (!value || typeof value !== "object") return null;
    const status = value as Record<string, unknown>;
    if (
      !["live", "fallback", "off"].includes(String(status.mode)) ||
      !["connecting", "connected", "failed"].includes(String(status.state))
    ) {
      return null;
    }
    return status as unknown as StreamStatus;
  } catch {
    return null;
  }
}

export function createTickBatcher(
  apply: (ticks: Tick[]) => void,
  intervalMs = 250,
): { push(tick: Tick): void; dispose(): void } {
  let pending = new Map<string, Tick>();
  let timer: ReturnType<typeof setTimeout> | undefined;
  const flush = () => {
    timer = undefined;
    const batch = [...pending.values()];
    pending = new Map();
    if (batch.length) apply(batch);
  };
  return {
    push(tick) {
      pending.set(`${tick.exchange}:${tick.symbol}`, tick);
      if (timer === undefined) timer = setTimeout(flush, intervalMs);
    },
    dispose() {
      if (timer !== undefined) clearTimeout(timer);
      timer = undefined;
      pending.clear();
    },
  };
}
