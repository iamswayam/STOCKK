import assert from "node:assert/strict";
import test from "node:test";
import { parseTickEvent } from "../src/stream.ts";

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
