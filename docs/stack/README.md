# Technology Stack

This index records each technology's purpose, exact location, stage, and status. Technology details are grouped by runtime, quality, and CI; add a page when a technology is introduced.

| Stack | Purpose | Where used | Introduced in stage | Status |
|---|---|---|---|---|
| Python 3.12+ | Backend runtime | `backend/` | S0 | In use |
| FastAPI and Uvicorn | HTTP API and ASGI server | `backend/src/stockk/` | S0-S1 | Health endpoint only |
| uv | Dependency management and package build | `backend/pyproject.toml`, `backend/uv.lock` | S0-S1 | In use |
| Ruff | Lint and format | `backend/pyproject.toml`, `.pre-commit-config.yaml` | S1 | Configured |
| mypy | Strict type checking | `backend/pyproject.toml` | S1 | Configured |
| pytest and pytest-cov | Tests and coverage gate | `backend/tests/`, `backend/pyproject.toml` | S1 | Configured |
| import-linter | Architecture contracts | `backend/pyproject.toml` | S1 | Configured |
| pre-commit | Local lint, format, and commit-message hooks | `.pre-commit-config.yaml` | S1 | Configured |
| GitHub Actions | CI quality gates | `.github/workflows/ci.yml` | S1 | Configured |

## Planned (not yet introduced)

The following packages were removed from direct runtime or development declarations because no S1 application code uses them. Their intended stages are tentative until the relevant stage checklist and ADR are implemented. HTTPX remains a development-only TestClient dependency; it is recorded here because its runtime declaration was removed. Uvicorn remains a runtime dependency without its unused `standard` extra.

| Package | Intended purpose | Intended stage |
|---|---|---|
| `httpx` | TestClient transport only; development dependency in S1 | S1 |
| `kotakneoapi` | Optional read-only portfolio context; no order execution | S9 |
| `langchain` | LLM provider integration behind infrastructure adapters | S6 |
| `langchain-google-genai` | Candidate Gemini adapter | S6 |
| `langchain-groq` | Candidate Groq adapter | S6 |
| `langgraph` | Bounded research-agent workflow | S7 |
| `numpy` | Portfolio calculations if needed by scoped use cases | S9 |
| `pandas` | Market-data normalization if required by the adapter | S4 |
| `psycopg[binary]` | PostgreSQL driver for persistence | S9 |
| `pydantic` | Explicit application/domain validation where needed | S2 |
| `pydantic-settings` | Typed application configuration | S2 |
| `python-dotenv` | Local environment-file loading if needed | S2 |
| `pyright` | Alternative type checker; strict mypy was selected instead | S1 (replaced, not planned) |
| `sqlalchemy` | Persistence adapter and ORM | S9 |
| `pytest-asyncio` | Async adapter tests if later required | S4-S5 (only if needed) |

## Technology notes

- [Runtime](./runtime/README.md)
- [Quality tooling](./quality/README.md)
- [CI](./ci/README.md)
