# Technology Stack

This index records each technology's purpose, exact location, stage, and status. Technology details are grouped by runtime, frontend, storage, quality, CI, and providers.

| Stack | Purpose | Where used | Introduced in stage | Status |
|---|---|---|---|---|
| Python 3.12+ | Backend runtime | `backend/` | S0 | In use |
| FastAPI and Uvicorn | HTTP API and ASGI server | `backend/src/stockk/` | S0-S1 | Health and read-only market-data endpoints |
| pydantic-settings | Environment-backed immutable settings | `backend/src/stockk/core/config.py` | S2 | In use |
| Pydantic (transitive) | Settings field validation | `backend/src/stockk/core/config.py` | S2 | Transitive dependency |
| structlog | Structured application and stdlib logging | `backend/src/stockk/core/logging.py` | S2 | In use |
| yfinance | Unofficial read-only quote, history, and fundamentals source | `backend/src/stockk/infrastructure/market_data/` | S4-S5 | Integrated behind application ports; may break or rate-limit |
| HTTPX | Async HTTP for configured news feeds | `backend/src/stockk/infrastructure/news/` | S5 | Runtime dependency; explicit timeouts, redirect cap, response-size cap |
| defusedxml | Safe RSS/Atom XML parsing | `backend/src/stockk/infrastructure/news/` | S5 | Runtime dependency; rejects dangerous entity declarations |
| sqlite3 | Local market-data cache and readiness probe | `backend/src/stockk/infrastructure/market_data/cache.py` | S4 | Python standard library |
| uv | Dependency management and package build | `backend/pyproject.toml`, `backend/uv.lock` | S0-S1 | In use |
| Ruff | Lint and format | `backend/pyproject.toml`, `.pre-commit-config.yaml` | S1 | Configured |
| mypy | Strict type checking | `backend/pyproject.toml` | S1 | Configured |
| pytest and pytest-cov | Tests and coverage gate | `backend/tests/`, `backend/pyproject.toml` | S1 | Configured |
| import-linter | Architecture contracts | `backend/pyproject.toml` | S1 | Configured |
| pre-commit | Local lint, format, and commit-message hooks | `.pre-commit-config.yaml` | S1 | Configured |
| GitHub Actions | CI quality gates | `.github/workflows/ci.yml` | S1 | Configured |
| React, TypeScript, Vite, React Router | Typed browser application and local dev proxy | `frontend/` | F1 | Dashboard and About routes |
| TanStack Query | API request state and bounded browser caching | `frontend/src/app/`, `frontend/src/features/` | F1 | Configured to avoid automatic provider refresh |
| CSS Modules and design tokens | Component styling and light/dark themes | `frontend/src/shared/theme/` | F1 | In use |
| Fontsource variable fonts | Self-hosted Latin display, UI, and code fonts | `frontend/src/shared/theme/fonts.css` | F1 | In use; no remote font requests |
| Radix UI and lucide-react | Accessible controls and interface icons | `frontend/src/shared/ui/` | F1 | Primitives only |
| Vitest, Testing Library, MSW | Offline component and integration tests | `frontend/tests/` | F1 | 85% coverage threshold |

## Planned (not yet introduced)

The following packages were removed from direct runtime or development declarations because no S1 application code used them. Their intended stages are tentative until the relevant stage checklist and ADR are implemented. Uvicorn remains a runtime dependency without its unused `standard` extra.

| Package | Intended purpose | Intended stage |
|---|---|---|
| `kotakneoapi` | Optional read-only portfolio context; no order execution | S9 |
| `langchain` | LLM provider integration behind infrastructure adapters | S6 |
| `langchain-google-genai` | Candidate Gemini adapter | S6 |
| `langchain-groq` | Candidate Groq adapter | S6 |
| `langgraph` | Bounded research-agent workflow | S7 |
| `numpy` | Portfolio calculations if needed by scoped use cases | S9 |
| `psycopg[binary]` | PostgreSQL driver for persistence | S9 |
| `pyright` | Alternative type checker; strict mypy was selected instead | S1 (replaced, not planned) |
| `sqlalchemy` | Persistence adapter and ORM | S9 |
| `pytest-asyncio` | Async adapter tests if later required | S4-S5 (only if needed) |

## Technology notes

- [Runtime](./runtime/README.md)
- [Quality tooling](./quality/README.md)
- [CI](./ci/README.md)
- [Free-tier provider registry](./providers/README.md)
- [Storage](./storage/README.md)
- [Frontend](./frontend/README.md)
