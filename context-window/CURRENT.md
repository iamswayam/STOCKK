# Current Project Snapshot

## Project one-liner
Evidence-driven research intelligence for Indian equity markets.

## Current stage and status
S3 Domain model — implemented, verified, and committed on `feat/s3-domain-model`; [PR #3](https://github.com/iamswayam/STOCKK/pull/3) is open. S2 merged as PR #2.

## Architecture in 5 lines
- Domain is immutable, framework-independent Python and imports no third-party packages.
- Application owns use cases and ports; agents and infrastructure depend inward on them.
- Infrastructure adapts external data; interfaces expose operational/business HTTP routes.
- Core owns technical plumbing and imports no other STOCKK layer.
- Bootstrap composes the application; evidence flows from adapters through agents to API reports.

## What exists
- Domain values for instruments, quotes, price bars, fundamentals, headlines, source evidence, findings, and reports.
- Validated Decimal/UTC invariants, deterministic evidence IDs, and report-level citation integrity.
- Immutable core settings, structured logging, request correlation, layer-owned errors, `/health`, and `/ready`.
- Ruff, strict mypy, pytest coverage gate, import-linter, pre-commit, and CI policy checks.
- Zero-cost provider policy and planned-provider registry; no providers are integrated.

## What does not exist yet
- Market data or news adapters, caching/throttling, LLM integrations, agents, or persistence.
- Business routes; future routes belong under `/api/v1`.
- Investment advice or order execution.

## Domain vocabulary
- `Instrument`: exchange plus normalized symbol; NSE/BSE.
- `Quote`: current and previous close, volume, UTC observation time.
- `PriceBar`: daily OHLCV values and trading date.
- `FundamentalsSnapshot`: optional Decimal metrics; at least one must exist.
- `NewsItem`: headline/link metadata only; optional instrument.
- `SourceRef`: provider slug and optional source URL.
- `Evidence`: typed sourced data with deterministic `ev_` ID.
- `Finding`: confidence-rated statement citing evidence IDs.
- `ResearchReport`: findings, evidence, limitations; validates citation integrity.

## Key decisions
- Monetary and ratio values use finite Decimal; domain datetimes use UTC.
- Reports reject missing citations, duplicate evidence IDs, and unrelated non-news evidence.
- The domain has no buy/sell/hold recommendation type; confidence and limitations support research only.

## Next step
Await S3 review and merge; then start S4 market-data port/adapter work.

## Pointers
- [Stage checklist](../docs/checklist/v1-checklist.md)
- [Domain model LLD](../docs/architecture/lld/domain-model.md)
- [Backend skeleton LLD](../docs/architecture/lld/backend-skeleton.md)
- [Core and API foundations LLD](../docs/architecture/lld/core-and-api-foundations.md)
- [Evidence-first domain ADR](../docs/architecture/adr/0007-evidence-first-domain-model.md)
- [Technology stack](../docs/stack/README.md)
- [Engineering workflow](../docs/engineering/workflow.md)
