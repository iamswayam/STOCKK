# V1 Delivery Checklist

Complete only the current stage. Each task should be evidenced in its pull request and context log.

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

- [ ] S6.1 Define the application-owned LLM port - _not started_
- [ ] S6.2 Add request tracing and safe provider configuration - _not started_
- [ ] S6.3 Add a fallback chain, per-run request budget, and deterministic fake LLM - _not started_
- [ ] S6.4 Document the LLM adapter and stack choices - _not started_

## S7 — First research agent

- [ ] S7.1 Build a bounded LangGraph research workflow - _not started_
- [ ] S7.2 Compute indicators in code and require evidence references; use LLM only for reasoning - _not started_
- [ ] S7.3 Test grounded answers and insufficient-evidence behavior - _not started_
- [ ] S7.4 Document the agent state and workflow LLD - _not started_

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

## Frontend track

### F1 — Frontend foundation

- [x] F1.1 Establish React, strict TypeScript, Vite, API contract types, and one frontend CI job - _implemented; CI validation pending, 2026-12-03_
- [x] F1.2 Add the app shell, self-hosted fonts, and persistent themes - _implemented; browser check pending, 2026-12-03_
- [x] F1.3 Add search, dense watchlist table, bounded quote requests, and market headlines - _implemented; live-data check pending, 2026-12-03_
- [x] F1.4 Add same-page About, four focused tests, and lean F1 records - _implemented; local tests pending CI, 2026-12-03_

### F2 — Instrument detail

- [ ] F2.1 Build the instrument detail page with quote and price chart - _planned_
- [ ] F2.2 Add fundamentals, news, and an evidence panel - _planned_
