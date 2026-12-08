# V1 Delivery Checklist

Complete only the current stage. Each task should be evidenced in its pull request and context log.

## R0 — Lean rules

- [x] R0.1 Replace heavyweight working rules and simplify backend CI/config - _done, 2026-12-04_

## S0 — Foundation

- [x] S0.1 Establish repository governance and pull request guidance - _done, 2026-12-02_
- [x] S0.2 Create the documentation and architecture skeleton - _done, 2026-12-02_
- [x] S0.3 Record clean-architecture and workflow decisions - _done, 2026-12-02_
- [x] S0.4 Establish the context-window snapshot and append-only stage log - _done, 2026-12-02_
- [x] S0.5 Replace the root README with the project entry point and staged roadmap - _done, 2026-12-02_

## S1 — Architecture skeleton, tooling, and CI

- [x] S1.1 Add the clean-architecture package skeleton and module LLD - _done, 2026-12-03_
- [x] S1.2 Configure uv, Ruff, strict mypy, and pytest - _done, 2026-12-03_
- [x] S1.3 Add import-linter contracts and pre-commit hooks - _done, 2026-12-03_
- [x] S1.4 Add GitHub Actions CI for lint, types, tests, and architecture contracts - _done, 2026-12-03_

## S2 — Core

- [x] S2.1 Add immutable settings and environment validation - _done, 2026-12-03_
- [x] S2.2 Add structured logging and domain/application errors with API mapping - _done, 2026-12-03_
- [x] S2.3 Add request-ID propagation and readiness checks - _done, 2026-12-03_
- [x] S2.4 Test core/API contracts and document the module LLD - _done, 2026-12-03_
- [x] S2.5 Record the zero-cost policy and free-tier provider registry - _done, 2026-12-03_

## S3 — Domain model

- [x] S3.1 Define Exchange, Instrument, Quote, and PriceBar with validated invariants - _done, 2026-12-03_
- [x] S3.2 Define FundamentalsSnapshot and headline-only NewsItem - _done, 2026-12-03_
- [x] S3.3 Define Evidence provenance, deterministic IDs, and pure factories - _done, 2026-12-03_
- [x] S3.4 Define Finding and ResearchReport; enforce Evidence-first invariants and domain tests - _done, 2026-12-03_

## S4 — Market data

- [x] S4.1 Define the application-owned provider port and sourced provenance - _done, 2026-12-03_
- [x] S4.2 Add Yahoo quote and inclusive daily-history adapter behind throttling and normalization - _done, 2026-12-03_
- [x] S4.3 Add SQLite TTL cache, stale-if-error, and cache readiness - _done, 2026-12-03_
- [x] S4.4 Add quote/history endpoints and offline tests for provider, cache, throttle, and error mapping - _done, 2026-12-03_
- [x] S4.5 Document settings, provider limitations, market-data LLD, ADR, and stack entries - _done, 2026-12-03_

## S5 — Fundamentals and news

- [x] S5.1 Define source ports and use cases for fundamentals and news - _done, tests passed 2026-12-03_
- [x] S5.2 Implement Yahoo fundamentals and configured headline-news adapters - _done; offline and Yahoo live passed, RSS skipped 2026-12-03_
- [x] S5.3 Normalize source metadata into company-specific and market-wide evidence - _done, known-answer tests passed 2026-12-03_
- [x] S5.4 Add read-only API routes, offline adapter/cache tests, and S5 design documentation - _done, 243 tests passed 2026-12-03_
- [x] S5.5 Changelog system created and backfilled (v0.0.1 to v0.5.0) - _done, 2026-12-03_

## S6 — LLM boundary

- [x] S6.1 Define the application-owned LLM port - _done, 2026-12-06_
- [x] S6.2 Add request tracing and safe provider configuration - _done, offline-tested 2026-12-06_
- [x] S6.3 Add a fallback chain, usage limits, and deterministic fake LLM - _done, offline-tested 2026-12-06_
- [x] S6.4 Document the LLM adapter and stack choices - _done, 2026-12-06_

## S7 — First research agent

- [x] S7.1 Build a bounded LangGraph research workflow - _done, 2026-12-06_
- [x] S7.2 Compute indicators in code and require evidence references; use LLM only for reasoning - _done, 2026-12-06_
- [x] S7.3 Test grounded answers and insufficient-evidence behavior - _done, offline-tested 2026-12-06_
- [x] S7.4 Document the agent state and workflow - _done, 2026-12-06_

## S8 — Multi-agent supervisor

- [ ] S8.1 Define supervisor state and agent delegation contracts - _not started_
- [ ] S8.2 Route research tasks through bounded specialist agents - _not started_
- [ ] S8.3 Add supervision limits and failure-path tests - _not started_
- [ ] S8.4 Document routing and evidence aggregation - _not started_

## S9 — Persistence and portfolio context

- [ ] S9.1 Define persistence ports and research-history models - _not started_
- [ ] S9.2 Persist reports with evidence provenance - _not started_
- [ ] S9.3 Add user-provided portfolio context without broker execution - _not started_
- [ ] S9.4 Test access boundaries, migrations, and persistence behavior - _not started_

## L1 — Live data (planned)

- [x] L1.1 Add owner-approved Kotak Neo login with TOTP generated from the local secret - _implemented; live login not run, 2026-12-04_
- [x] L1.2 Stream live quotes over SSE; search symbols from the daily broker scrip list - _implemented and offline-tested, 2026-12-04_
- [x] L1.3 Keep Yahoo as delayed fallback; broker integration remains read-only - _implemented and offline-tested, 2026-12-04_

## L2 — Terminal UI (planned)

- [x] L2.1 Build the single-page Preact interface with plain CSS, local search, watchlist, SSE, and daily-close chart - _done, 2026-12-04_
- [x] L2.2 Use one Source Sans 3 variable font, tabular figures, and Light/Dark/System themes - _done, 2026-12-04_
- [x] L2.3 Keep production JavaScript below 40 KB gzip - _11.09 KB JS, 2.38 KB CSS, 28.87 KB latin font; verified 2026-12-04_

## T1 — Technicals and editorial interface

- [x] T1.1 Add Decimal technical indicators, deterministic signals, evidence, and API route - _done, 2026-12-05_
- [x] T1.2 Add lazy Fundamentals and Technicals tabs with cached headline rail - _done, 2026-12-05_
- [x] T1.3 Use Source Serif 4 and responsive three-column layout within bundle budgets - _done; browser checked, 2026-12-05_

## C1 — Candlestick chart

- [x] C1.1 Add lazy Lightweight Charts candlesticks, volume, ranges, attribution, and bounded Kotak live-candle updates - _done, 2026-12-05_

## N1 — GDELT news index

- [x] N1.1 Add terms-approved GDELT headlines, source selection, cache/throttle safeguards, and rail attribution - _done, 2026-12-05_

## A2 — Agent accuracy and Ask panel

- [x] A2.1 Write checked comparisons into evidence and support concurrent multi-tool decisions - _done, 2026-12-07_
- [x] A2.2 Add the session Ask panel with cited answers, controls, and usage display - _implemented; normal fixture checked at 1400/390 light/dark, degraded/429/503 at 390 dark; 8-second fixture not verified, 2026-12-07_
- [x] A2.3 Document the agent flow, budgets, code map, and roadmap - _done, 2026-12-07_
