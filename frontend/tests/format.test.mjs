import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { formatAgentUsageLine, parseAgentAnswer, shortenEvidenceId } from "../src/agent.ts";
import {
  formatCrores,
  formatFractionPercent,
  formatISTTime,
  formatMetricValue,
  formatPercent,
  formatRupees,
  formatSignedChange,
  formatVolume,
} from "../src/format.ts";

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

test("rupee values format in crores without losing large-number precision", () => {
  assert.equal(formatCrores("18155164401664"), "18,15,516.44");
});

test("fundamental fractions convert to percentage points", () => {
  assert.equal(formatFractionPercent("0.12"), "12.00%");
});

test("missing metrics render as an em dash", () => {
  assert.equal(formatMetricValue(null), "—");
});

test("agent answer parser accepts the fixture and rejects missing fields", () => {
  const fixture = JSON.parse(
    readFileSync(new URL("./fixtures/agent-answer.json", import.meta.url), "utf8"),
  );
  assert.equal(parseAgentAnswer(fixture)?.summary, "RELIANCE is not overbought.");
  assert.equal(parseAgentAnswer({ summary: fixture.summary }), null);
});

test("evidence chips use the first six id characters", () => {
  assert.equal(shortenEvidenceId("ev_c8fcbd2ad6816ada"), "ev_c8f");
});

test("agent usage footer formats both daily provider limits", () => {
  assert.equal(
    formatAgentUsageLine({
      providers: {
        gemini: { requests: 4, input_tokens: 20, output_tokens: 12, limit: 500, remaining: 496 },
        groq: { requests: 2, input_tokens: 10, output_tokens: 8, limit: 1000, remaining: 998 },
      },
    }),
    "AI requests today: gemini 4 / 500 · groq 2 / 1000",
  );
});
