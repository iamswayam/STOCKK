# Current Project Snapshot

## Project
Evidence-driven, read-only research for Indian equity markets.

## Current stage and status
T1 is implemented on `feat/t1-technicals-ui`; PR #14 is open.
Broker remains disabled; CI status is tracked on GitHub.

## Architecture
- Domain -> application -> agents / infrastructure / interfaces; bootstrap wires adapters.
- Application use cases use provider ports; domain computations use Decimal and stdlib only.
- Evidence records identify source, input bars, and the indicator value.
- Kotak remains isolated in infrastructure and read-only; Yahoo is delayed fallback.

## What exists
Yahoo quotes/history/fundamentals, technical indicators, searchable watchlist, tabs, chart, and headlines rail.
No LLM, research agent, supervisor, persistence, or portfolio context.

## Key decisions
Frontend uses Preact, strict TypeScript, one CSS file, and one Source Serif 4 variable font.
Weight-only latin font is 50.94 KB; optical-size build is 122.36 KB and exceeds the 100 KB cap.
Desktop is watchlist 320px | main fluid | rail 340px; narrower widths stack rail below main or all panels.
ROE and dividend yield are displayed as fractions times 100; debt/equity as a multiple.
Market cap, revenue, and net income are rupees divided by 10,000,000 for crores.
Yahoo returned dividendYield=0.45 percentage points; the normalized fraction displays about 0.4%.

## Next step
Complete T1.1 fixes and check CI for open PR #14.

## Pointers
- Endpoints: `/api/v1/instruments/{exchange}/{symbol}/technicals`, `/fundamentals`, `/news`,
  `/history`, `/api/v1/news`, `/api/v1/search`, and `/api/v1/stream`.
- Layout: scrollable three-column desktop; two-column tablet; stacked mobile under 800px.
- `frontend/src`: App, StockPanel, Watchlist, Search, Chart, api, stream, store, format, theme, styles.
- Commands: backend `uv run pytest -v -x`; frontend `npm run typecheck`, `npm test`, `npm run build`.
- [Checklist](../docs/checklist/v1-checklist.md) · [Architecture](../docs/architecture/README.md)
