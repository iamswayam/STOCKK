# Current Project Snapshot

## Project
Evidence-driven, read-only research for Indian equity markets.

## Current stage and status
L1 implemented on `feat/l1-live-data`; offline validation and PR remain. Live login was not run.
S5 is merged as PR #5. PR #6 is closed unmerged; its branch remains for reference.

## Architecture
- Domain -> application -> agents / infrastructure / interfaces.
- Bootstrap wires adapters; outside services sit behind application ports.
- Domain and application expose Instruments and LiveTicks, never broker tokens.
- Kotak SDK and TOTP dependencies are isolated under `infrastructure/kotak`.
- Evidence retains source and retrieval provenance; the backend stays read-only.

## What exists
Yahoo quotes/history and fundamentals, headlines, health/readiness, broker status, symbol search,
and SSE quotes with delayed Yahoo fallback. Broker access is disabled by default.

## What does not exist yet
No LLM, research agent, supervisor, persistence, portfolio context, or new frontend.

## Key decisions
Kotak Neo is owner-selected; token availability and the two-session risk with NiftyBot remain
unverified. Zerodha Kite was rejected: its free plan lacks market data; paid is Rs 500/month.
Yahoo remains fallback and fundamentals source. The UI will be rebuilt with Preact, plain CSS,
no router/component kit, Source Sans 3 with tabular figures, Light/Dark, under 40 KB JavaScript.
Broker data is personal-use only; credentials and session tokens are never written to disk.

## Next step
Complete L1.1 checks and push to existing PR #10 without merging; owner runs live checks.
L1.1 reports sanitized Kotak failure stage/reason, stops credential retries, and rate-limits new login cycles to 10 minutes.
Owner-run login-only check: `uv run python scripts/kotak_login_check.py --method sdk` or `--method niftybot`; no live check was run.

## Pointers
- Endpoints: `GET /api/v1/broker/status`, `GET /api/v1/search?q=&limit=10`,
  `GET /api/v1/stream?symbols=NSE:RELIANCE,NSE:TCS`, and `GET /api/v1/news`.
- LiveTick: Instrument, Decimal price/previous-close/OHLC, integer volume, UTC `as_of`;
  `change_percent` uses percentage points. Stream events label `source` and `delayed`.
- [Checklist](../docs/checklist/v1-checklist.md) · [Architecture](../docs/architecture/README.md)
