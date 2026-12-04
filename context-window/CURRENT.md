# Current Project Snapshot

## Project
Evidence-driven, read-only research for Indian equity markets.

## Current stage and status
L2 terminal UI and backend timestamp/SSE rounding fixes are on `feat/l2-terminal-ui`.
PR #10 is merged. Kotak TOTP/MPIN and the live WebSocket connected in the owner's session.

## Architecture
- Domain -> application -> agents / infrastructure / interfaces; bootstrap wires adapters.
- External services sit behind application ports; domain and application stay framework-free.
- Kotak SDK and WebSocket details stay inside `infrastructure/kotak`.
- Evidence retains source and retrieval provenance; the backend has no order execution.

## What exists
Yahoo quotes/history/fundamentals, headlines, broker status, search, SSE, and local Preact terminal.
Kotak is optional; the UI can display delayed Yahoo data without broker credentials.

## What does not exist yet
No LLM, research agent, supervisor, persistence, or portfolio context.

## Key decisions
Kotak Neo is owner-selected; keep the app local and read-only. Yahoo is delayed fallback and the
fundamentals source. Frontend uses Preact, strict TypeScript, one CSS file, no router or component
kit, one latin Source Sans 3 variable font, and Light/Dark/System themes. Prices remain decimal
strings for display; numbers are used for chart coordinates only.

## Next step
Review the PR and CI. The requested <80 dependency budget was not met: npm resolves 88 installed packages.

## Frontend map and commands
`frontend/src`: main.tsx, App.tsx, api.ts, stream.ts, store.ts, format.ts, Watchlist.tsx,
Search.tsx, StockPanel.tsx, Chart.tsx, theme.ts, styles.css. Four pure Node test files are in tests/.
From `backend/`: `uv run uvicorn stockk.main:app` with `STOCKK_BROKER_ENABLED=false`.
From `frontend/`: `npm ci`; `npm run dev`. Quality: `npm run typecheck`, `npm test`, `npm run build`.
Vite proxies `/api` and `/health` to `127.0.0.1:8000`; decimals remain strings except chart math.
Latest build: JS 11.09 KB gzip, CSS 2.38 KB gzip, latin variable font 28.87 KB. Package lock has 138 non-root entries.

## Pointers
- Endpoints: `/api/v1/broker/status`, `/api/v1/search`, `/api/v1/stream`, `/api/v1/instruments/{exchange}/{symbol}/history`.
- LiveTick `as_of` is UTC; Kotak wall-clock timestamps are interpreted as IST. SSE changes use 2-place half-even strings.
- [Checklist](../docs/checklist/v1-checklist.md) · [Architecture](../docs/architecture/README.md)
