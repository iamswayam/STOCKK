import assert from "node:assert/strict";
import test from "node:test";
import { createTickBatcher } from "../src/stream.ts";

test("several ticks in one window apply in one batch", async () => {
  const batches = [];
  const batcher = createTickBatcher((ticks) => batches.push(ticks), 25);
  const tick = (symbol, price) => ({
    exchange: "NSE",
    symbol,
    price: String(price),
    previous_close: "100",
    open: "100",
    high: "101",
    low: "99",
    change: "0",
    change_percent: "0",
    volume: 1,
    as_of: "2026-12-04T03:45:55+00:00",
    source: "yfinance",
    delayed: true,
  });
  batcher.push(tick("TCS", 100));
  batcher.push(tick("TCS", 101));
  batcher.push(tick("INFY", 50));
  await new Promise((resolve) => setTimeout(resolve, 40));
  batcher.dispose();
  assert.equal(batches.length, 1);
  assert.equal(batches[0].length, 2);
  assert.equal(batches[0][0].price, "101");
});
