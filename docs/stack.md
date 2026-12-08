# Technology and Providers

## Runtime and tooling

| Technology | Purpose | Where used |
|---|---|---|
| Python 3.12+ | Backend runtime | `backend/src/stockk/` |
| FastAPI, Uvicorn | HTTP API and ASGI server | Backend API |
| pydantic-settings, Pydantic | Validated environment-backed configuration | `backend/src/stockk/core/` |
| structlog | Structured application logging | `backend/src/stockk/core/` |
| httpx, requests | Async HTTP adapters and Kotak authentication | `backend/src/stockk/infrastructure/` |
| defusedxml | Safe RSS/Atom parsing | `backend/src/stockk/infrastructure/news/` |
| yfinance | Yahoo market-data adapter | `backend/src/stockk/infrastructure/market_data/` |
| kotakneoapi, pyotp | Optional read-only broker integration | `backend/src/stockk/infrastructure/kotak/` |
| LangGraph | Bounded research workflow | `backend/src/stockk/agents/` |
| uv | Backend dependency and lockfile management | `backend/pyproject.toml`, `backend/uv.lock` |
| uv-build | Backend package builds | `backend/pyproject.toml` |
| Ruff, mypy, import-linter | Lint, formatting, typing, architecture checks | `backend/pyproject.toml`, CI |
| pytest | Backend tests | `backend/tests/` |
| pre-commit | Local repository hooks | `.pre-commit-config.yaml` |
| Preact, TypeScript, Vite | Browser application and build | `frontend/` |
| `@preact/preset-vite` | Preact support in Vite | `frontend/vite.config.ts` |
| Lightweight Charts | Candlestick charts | `frontend/src/Chart.tsx` |
| Source Serif 4 font package | Interface typeface | `frontend/src/styles.css` |
| Node test runner | Frontend tests | `frontend/tests/` |
| GitHub Actions | Backend and frontend CI | `.github/workflows/ci.yml` |

## Providers and limits

| Provider | Used for | Key | Limits | Terms and caveats | Status |
|---|---|---:|---|---|---|
| Kotak Neo | Live market data | Yes | Not stated here | Owner's account; read-only, personal use | Optional |
| Yahoo Finance via yfinance | Delayed fallback, history, fundamentals | No | May be rate-limited | Unofficial access; may change without notice | Integrated |
| GDELT DOC 2.0 | Headline titles and links | No | Not stated here | Citation required; no article text | Integrated |
| Gemini `gemini-3.5-flash-lite` | Agent reasoning | Yes | 15 requests/minute, 500/day | Free-tier data may be used by Google; public data only | Integrated |
| Groq `openai/gpt-oss-120b` | Agent fallback | Yes | 30 requests/minute, 1,000/day, 8,000 tokens/minute, 200,000 tokens/day | Free-tier service; do not send secrets | Integrated |
| TradingView Lightweight Charts | Candlestick charts | No | — | Apache-2.0; attribution shown | Integrated |
| Source Serif 4 | Interface typeface | No | — | SIL Open Font License | Integrated |

## Rejected or deferred

- Zerodha Kite: market data is paid.
- Google News RSS and publisher RSS: terms do not permit or do not establish approved automated use.
- Tavily: deferred optional agent search, at most 20 credits/day; owner approval required.
