# Current Project Snapshot

## Project one-liner
Evidence-driven research intelligence for Indian equity markets.

## Current stage and status
S5 is merged as PR #5. F1 implementation is on `feat/f1-frontend-foundation`; frontend install and
local verification did not complete. The owner completed backend tests: 244 passed, 3 deselected,
96.02% coverage. PR is pending.

## Architecture in 5 lines
- Domain is immutable, framework-independent Python.
- Application owns use cases and provider ports.
- Infrastructure adapts free public data sources and owns caching.
- Interfaces expose read-only, evidence-linked market data.
- Bootstrap composes adapters; evidence flows to API responses.

## What exists
- Read-only quotes, price history, fundamentals, headlines, health, and readiness.
- Yahoo market data and fundamentals; no news feeds are enabled by default.
- A React dashboard with search, a saved watchlist, quote table, headlines, themes, and About.
- Four focused frontend test files, generated API types, and a local API proxy.

## What does not exist yet
- Approved news feeds, LLM integrations, agents, reports, or durable research persistence.
- Investment advice, broker integration, or order execution.
- F2 instrument detail, charts, fundamentals, and news pages.

## Frontend map
- `frontend/src/app/` — app shell, providers, and dashboard entry.
- `frontend/src/features/` — search, watchlist, and dashboard.
- `frontend/src/shared/` — API client, UI, theme, and formatting.

## Key decisions
- Numeric API values remain decimal strings until display; times render in IST.
- Quote requests are bounded and independent; no polling or focus refetch.
- News is title/link only and only available when an approved feed is configured.
- The frontend uses local assets and Vite's local backend proxy.

## Next step
Use PR CI for frontend verification; report the interrupted backend suite honestly, then open the
F1 pull request without merging.

## Pointers
- [Stage checklist](../docs/checklist/v1-checklist.md)
- [Frontend design system](../docs/architecture/lld/frontend-design-system.md)
- [Frontend ADR](../docs/architecture/adr/0012-frontend-foundation.md)
- [Technology stack](../docs/stack/README.md)
