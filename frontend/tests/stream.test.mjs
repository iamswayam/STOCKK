import assert from "node:assert/strict";
import test from "node:test";
import { parseTickEvent } from "../src/stream.ts";
import { parseTechnicalsResponse } from "../src/api.ts";
import { istDate, mapHistoryRows, mergeLiveTick } from "../src/chartData.ts";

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

test("history rows map decimal OHLC strings to chart candles", () => {
  assert.deepEqual(
    mapHistoryRows([{
      trading_date: "2026-12-04",
      open: "101.25",
      high: "104.50",
      low: "99.75",
      close: "103.10",
      volume: 12345,
    }]),
    [{
      time: "2026-12-04",
      open: 101.25,
      high: 104.5,
      low: 99.75,
      close: 103.1,
      volume: 12345,
    }],
  );
});

test("live Kotak ticks update today's candle or append a new day, while delayed ticks are ignored", () => {
  const candles = [{
    time: "2026-12-05",
    open: 99,
    high: 101,
    low: 98,
    close: 100,
    volume: 100,
  }];
  const liveTick = {
    ...tick,
    price: "102",
    open: "99",
    high: "103",
    low: "97",
    volume: 300,
    as_of: "2026-12-04T20:00:00Z",
    source: "kotak-neo",
    delayed: false,
  };
  assert.deepEqual(mergeLiveTick(candles, liveTick), [{
    ...candles[0],
    high: 103,
    low: 97,
    close: 102,
    volume: 300,
  }]);

  const nextDayTick = {
    ...liveTick,
    price: "105",
    open: "103",
    high: "106",
    low: "102",
    volume: 55,
    as_of: "2026-12-05T20:00:00Z",
  };
  assert.deepEqual(mergeLiveTick(candles, nextDayTick), [
    ...candles,
    { time: "2026-12-06", open: 103, high: 106, low: 102, close: 105, volume: 55 },
  ]);
  assert.equal(mergeLiveTick(candles, { ...liveTick, delayed: true }), candles);
  assert.equal(mergeLiveTick(candles, { ...liveTick, source: "yfinance" }), candles);
});

test("tick timestamp derives its IST date across UTC midnight", () => {
  assert.equal(istDate("2026-12-04T18:35:00Z"), "2026-12-05");
});
