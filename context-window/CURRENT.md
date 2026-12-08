# Current Project Snapshot

## Status
Research agent and Ask panel are available; A2 work is on `feat/a2-ask-tab`.
Broker remains disabled by default. Never start the backend for model-feature testing.
Tests block real Gemini and Groq requests; do not make real model calls.

## Architecture
- Domain -> application -> agents / infrastructure / interfaces; bootstrap composes dependencies.
- ResearchAgent uses LangGraph and the application-owned LanguageModel port.
- Market history is daily OHLCV; Kotak remains isolated, optional, and read-only.
- GDELT DOC 2.0 supplies cached, headline-only English/India news.

## Agent
- Models: Gemini `gemini-3.5-flash-lite`, then Groq `openai/gpt-oss-120b`; direct httpx REST.
- Routes: `POST /api/v1/agent/ask`, `GET /api/v1/agent/usage`.
- Tools: quote, price summary, technicals, fundamentals, and company news.
- Limits: 4 model calls, 6 distinct tools, 45 seconds, ~6,000 estimated input tokens.
- Gemini: 15/minute, 500/day; Groq: 30/minute, 1,000/day, 8,000 tokens/minute.
- Per-run citations are verified; one repair is allowed, then the agent degrades safely.
- Code writes Decimal comparisons into evidence summaries; one decision can run 1–3 tools concurrently.
- Temporary provider failures cool down for 60 seconds; ask cache lasts 600 seconds.
- Ask panel supports abort, elapsed progress, cited evidence, usage, and 10 in-memory answers per stock.
- A1.1 test network guard blocks real model calls; the prior startup incident is why server testing is prohibited.
- No order, trading, buy/sell/hold, or target-price capability.

## Product and pointers
- Frontend: Preact, strict TypeScript, Source Serif 4, local backend proxy, Ask and Headlines rail tabs.
- Market routes: `/api/v1/instruments/{exchange}/{symbol}/quote`, `/history`, `/technicals`,
  `/fundamentals`, `/news`; market news `/api/v1/news`; live feed `/api/v1/stream`.
- [Checklist](../docs/checklist/v1-checklist.md) · [Architecture](../docs/architecture/README.md)
- [Agent overview](../docs/agents/overview.md) · [Agent roadmap](../docs/agents/roadmap.md)
