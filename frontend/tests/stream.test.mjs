import assert from "node:assert/strict";
import test from "node:test";
import { parseTickEvent } from "../src/stream.ts";
import { parseTechnicalsResponse } from "../src/api.ts";

const tick = {
  exchange: "NSE",
  symbol: "RELIANCE",
  price: "100.25",
  previous_close: "100",
  open: "99",
  high: "101",
  low: "98",
  change: "0.25",
  change_percent: "0.25",
  volume: 12,
  as_of: "2026-12-04T03:45:55+00:00",
  source: "yfinance",
  delayed: true,
};

test("valid tick event parses to a typed row", () => {
  assert.deepEqual(parseTickEvent(JSON.stringify(tick)), tick);
});

test("malformed tick events are ignored", () => {
  assert.equal(parseTickEvent("{"), null);
  assert.equal(parseTickEvent(JSON.stringify({ ...tick, price: 100 })), null);
});

test("technicals response parser accepts metric values and rejects malformed groups", () => {
  const metric = { value: "12.34", signal: "above", evidence_id: "ev_123" };
  const response = {
    symbol: "RELIANCE",
    exchange: "NSE",
    trend: { sma20: metric, sma50: metric, sma200: metric, price: metric },
    momentum: { rsi14: metric, macd: { line: metric, signal: metric, histogram: metric } },
    volatility: {
      bollinger: { middle: metric, upper: metric, lower: metric, percent_b: metric },
      atr14: metric,
    },
    range: { high: metric, low: metric, pct_from_high: metric, pct_from_low: metric },
    bars_used: 220,
    as_of: "2026-12-04",
    from_cache: true,
    source_provider: "yfinance",
  };
  assert.equal(parseTechnicalsResponse(response)?.trend.sma20.evidence_id, "ev_123");
  assert.equal(parseTechnicalsResponse({ ...response, trend: {} }), null);
});
