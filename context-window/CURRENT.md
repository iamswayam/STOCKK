# Current Project Snapshot

## Project one-liner
Evidence-driven research intelligence for Indian equity markets.

## Current stage and status
S4 is implemented on `feat/s4-market-data`; [PR #4](https://github.com/iamswayam/STOCKK/pull/4) is open. Offline gates pass. Its one live run failed pre-fix; the compatibility fix is not live-retested. S3 is merged.

## Architecture in 5 lines
- Domain is immutable, framework-independent Python and imports no third-party packages.
- Application owns use cases and ports; the market-data port returns sourced values.
- Infrastructure adapts external data, throttles requests, and owns SQLite serialization/cache.
- Interfaces expose health/readiness and read-only market-data endpoints.
- Bootstrap composes adapters; evidence provenance flows from provider to domain evidence to API.

## What exists
- Domain instruments, quotes, daily bars, fundamentals/news values, evidence, and reports.
- Core settings, structured logging, request IDs, problem details, `/health`, and cache-backed `/ready`.
- Read-only quote/history routes via an offline-testable yfinance adapter, throttle, and SQLite TTL cache.
- Ruff, strict mypy, pytest coverage, import-linter, pre-commit, and CI policy checks.

## What does not exist yet
- Fundamentals/news providers, LLM integrations, agents, report workflows, or durable persistence.
- Investment advice, broker integration, or order execution.

## Domain vocabulary
- `Instrument`: normalized symbol and NSE/BSE exchange.
- `Quote`: Decimal price/previous close, volume, and UTC observation approximation.
- `PriceBar`: daily Decimal OHLCV and trading date.
- `FundamentalsSnapshot`: optional Decimal financial metrics.
- `NewsItem`: headline and link only, optionally instrument-scoped.
- `SourceRef`: provider slug plus optional URL.
- `Evidence`: typed sourced data with deterministic `ev_` ID.
- `Finding`: confidence-rated statement citing evidence IDs.
- `ResearchReport`: findings, evidence, and honest limitations with citation checks.
- `Sourced[T]`: application value plus source, UTC retrieval time, and cache provenance.

## Key decisions
- yfinance is unofficial and replaceable; Yahoo fast quote time is approximated by injected UTC clock.
- Caller history end dates are inclusive, capped at five years; yfinance receives exclusive end.
- Cache serves stale values only for provider-unavailable/rate-limit failures; readiness checks SQLite only.
- Provider calls, cache storage, and external dependencies remain outside domain/application rules.

## Next step
After S4 merges, read the checklist and begin S5 fundamentals/news ports and adapters.

## Pointers
- [Stage checklist](../docs/checklist/v1-checklist.md)
- [Market data LLD](../docs/architecture/lld/market-data.md)
- [Core and API foundations LLD](../docs/architecture/lld/core-and-api-foundations.md)
- [Domain model LLD](../docs/architecture/lld/domain-model.md)
- [Market data ADR](../docs/architecture/adr/0008-market-data-strategy.md)
- [Technology stack](../docs/stack/README.md)
