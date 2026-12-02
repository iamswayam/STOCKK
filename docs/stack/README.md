# Technology Stack

This index records the intended stack, its purpose, first-use stage, and current status. Create a per-technology page only when that technology is first used by an implementation stage.

| Stack | Purpose | Where used | Introduced in stage | Status |
|---|---|---|---|---|
| Python 3.12+ | Backend runtime | `backend/` | S0 | In use |
| FastAPI | HTTP API | `backend/src/stockk/main.py` | S0 | Health check only |
| uv | Python dependency and environment management | `backend/` | S0 | Project manifest and lockfile present |
| Ruff, mypy, pytest, import-linter, pre-commit, GitHub Actions | Code quality and CI gates | Backend and repository CI | S1 | Planned |
| LangGraph | Agent workflow orchestration | `agents/` | S7 | Planned |
| LangChain | LLM provider integration | `infrastructure/` | S6 | Planned |
