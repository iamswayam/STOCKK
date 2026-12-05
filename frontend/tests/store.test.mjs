import assert from "node:assert/strict";
import test from "node:test";
import { addInstrument, MAX_WATCHLIST, readWatchlist, removeInstrument, WATCHLIST_KEY } from "../src/store.ts";

const instrument = (symbol) => ({ exchange: "NSE", symbol });

test("adds and removes instruments by exchange and symbol", () => {
  const withItem = addInstrument([], instrument("TCS"));
  assert.equal(withItem.length, 1);
  assert.deepEqual(removeInstrument(withItem, "NSE:TCS"), []);
});

test("duplicate symbols do not expand the watchlist", () => {
  const items = [instrument("TCS")];
  assert.equal(addInstrument(items, instrument("TCS")), items);
});

test("watchlist is capped at twenty", () => {
  const items = Array.from({ length: MAX_WATCHLIST }, (_, index) => instrument(`S${index}`));
  assert.equal(addInstrument(items, instrument("EXTRA")), items);
});

test("corrupt storage falls back to default instruments", () => {
  const storage = { getItem: (key) => key === WATCHLIST_KEY ? "{" : null };
  assert.equal(readWatchlist(storage)[0].symbol, "RELIANCE");
});
