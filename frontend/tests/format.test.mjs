import assert from "node:assert/strict";
import test from "node:test";
import { formatISTTime, formatPercent, formatRupees, formatSignedChange, formatVolume } from "../src/format.ts";

test("rupee values use Indian grouping and two decimal places", () => {
  assert.equal(formatRupees("1234567.5"), "₹12,34,567.50");
});

test("signed change includes direction and sign", () => {
  assert.equal(formatSignedChange("12.5"), "▲ +₹12.50");
  assert.equal(formatSignedChange("-12.5"), "▼ -₹12.50");
});

test("percent remains in percentage points", () => {
  assert.equal(formatPercent("0.04"), "▲ +0.04%");
});

test("null formats as a dash and volume uses Indian grouping", () => {
  assert.equal(formatRupees(null), "—");
  assert.equal(formatVolume(1234567), "12,34,567");
});

test("UTC timestamps display in IST", () => {
  assert.equal(formatISTTime("2026-12-04T03:45:55+00:00"), "09:15:55");
});
