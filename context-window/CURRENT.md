# Current Project Snapshot

## Status
S6/S7 research-agent backend implemented on `feat/a1-research-agent`; PR and CI are pending.
Broker remains disabled by default. Tests block both model APIs; a prior backend startup unintentionally reached Gemini and Groq.

## Architecture
- Domain -> application -> agents / infrastructure / interfaces; bootstrap composes dependencies.
- ResearchAgent uses LangGraph; the application owns the LanguageModel port.
- Market-data history is daily OHLCV; Kotak remains isolated, optional, and read-only.
- GDELT DOC 2.0 supplies cached, headline-only English/India news.

## Agent
- Models: Gemini `gemini-3.5-flash-lite`, then Groq `openai/gpt-oss-120b`; direct httpx REST.
- Routes: `POST /api/v1/agent/ask`, `GET /api/v1/agent/usage`.
- Tools: quote, price summary, technicals, fundamentals, company news.
- Limits: 4 model calls, 6 distinct tools, 45 seconds, ~6,000 estimated input tokens.
- Provider daily ceilings: Gemini 500, Groq 1,000; skip at 90%; same question cache 600 seconds.
- Findings must cite collected evidence; one repair attempt, then cited-or-degraded response.
- Tools are subject-bound; no order, trading, buy/sell/hold, or target-price capability.

## Existing product
Yahoo quotes/history/fundamentals, Decimal technicals, watchlists, tabs, candles, volume, and headlines.
The frontend remains an interface-in-development for agent research.

## Pointers
- Market routes: `/api/v1/instruments/{exchange}/{symbol}/quote`, `/history`, `/technicals`,
  `/fundamentals`, `/news`; market news `/api/v1/news`; live feed `/api/v1/stream`.
- Frontend: Preact, strict TypeScript, Source Serif 4, local backend proxy.
- Validation: backend Ruff, mypy, import-linter, targeted pytest, and full `uv run pytest -q -x`.
- [Checklist](../docs/checklist/v1-checklist.md) · [Architecture](../docs/architecture/README.md)
