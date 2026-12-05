# Current Project Snapshot

## Project
Evidence-driven, read-only research for Indian equity markets.

## Current stage and status
N1 GDELT headlines are implemented on `feat/n1-gdelt-news`; PR status is tracked on GitHub.
Kotak remains disabled by default. GDELT market query returned 6/10 relevant headlines; company
queries were rate-limited during the one-time probe. Browser requests timed out with HTTP 503, so
live headline items were not verified.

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
Desktop is watchlist 320px | main fluid | rail 340px; narrower widths stack panels below 1200px.
Headlines use GDELT DOC 2.0, India/English filters, links only, and a 15-minute stale-if-error cache.

## Next step
Review N1 PR and CI; verify GDELT company relevance again after API rate limiting subsides.

## Pointers
- Endpoints: `/api/v1/instruments/{exchange}/{symbol}/technicals`, `/fundamentals`, `/news`,
  `/history`, `/api/v1/news`, `/api/v1/search`, and `/api/v1/stream`.
- Layout: scrollable three-column desktop; two-column tablet; stacked mobile under 800px.
- `frontend/src`: App, StockPanel, Watchlist, Search, Chart, api, stream, store, format, theme, styles.
- Commands: backend `uv run pytest -v -x`; frontend `npm run typecheck`, `npm test`, `npm run build`.
- [Checklist](../docs/checklist/v1-checklist.md) · [Architecture](../docs/architecture/README.md)
