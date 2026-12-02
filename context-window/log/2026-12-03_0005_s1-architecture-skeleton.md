# S1 Architecture Skeleton and Quality Gates

- **Timestamp (IST):** 2026-12-03 00:05 IST
- **Branch:** `feat/s1-architecture-skeleton`
- **Stage:** S1
- **Author (repository owner):** Swayam
- **What was implemented:** Added the clean-architecture package skeleton, moved `/health` into an API router included by the `create_app()` factory, added factory/HTTP/commit-policy tests, trimmed runtime dependencies to FastAPI and Uvicorn, configured quality and architecture gates, and added CI, Dependabot, and authorship policy.
- **Files added/changed (grouped):**
  - Backend architecture and tests: `backend/src/stockk/`, `backend/tests/`
  - Dependency and quality configuration: `backend/pyproject.toml`, `backend/uv.lock`, `.pre-commit-config.yaml`
  - Shared commit policy: `scripts/`, `.github/copilot-instructions.md`, `.github/pull_request_template.md`, `AGENTS.md`
  - CI: `.github/workflows/`, `.github/dependabot.yml`
  - Architecture and stack docs: `docs/architecture/`, `docs/stack/`, `docs/engineering/workflow.md`
  - Stage handoff: `docs/checklist/`, `context-window/CURRENT.md`, this log, and `context-window/README.md`
- **Decisions and why:** Keep only FastAPI and Uvicorn as runtime dependencies. Move HTTPX to dev dependencies for TestClient and record every other removed direct dependency with an intended stage. Use strict mypy, Ruff, pytest with a 90% coverage floor, import-linter contracts, pre-commit, and a single `ci-gate`. The repository owner remains the only commit author; the same message policy is checked locally and in PR CI.
- **Deviations from plan:** Removed the obsolete `stockk:main` hello-world console entry point along with its unused function; the ASGI entry point is now `stockk.main:app`. The factory unit test checks OpenAPI because the installed FastAPI version represents included routers lazily in `app.routes`; the integration test verifies the live endpoint.
- **Open questions:** No blockers. Require `ci-gate` in GitHub branch protection after this workflow is available on the base branch.
- **Next stage start here:** After S1 merges, read `AGENTS.md` and `context-window/CURRENT.md`, then implement only S2 in `docs/checklist/v1-checklist.md`.

## Verification

- `uv sync` — passed.
- `uv run ruff check .` and `uv run ruff check ../scripts` — passed.
- `uv run ruff format --check .` and `uv run ruff format --check ../scripts` — passed.
- `uv run mypy src tests` and `uv run mypy ../scripts/hooks/check_commit_message.py` — passed.
- `uv run lint-imports` — all 7 contracts kept.
- `uv run pytest --cov` — 10 passed; 100% coverage against the 90% minimum. Starlette emitted one TestClient/httpx deprecation warning.
- Import-linter proof: a temporary domain-to-infrastructure import broke the layer contract; a temporary domain-to-FastAPI import broke the framework contract. Both were removed, and the final baseline passed.
- `uv run pre-commit validate-config ../.pre-commit-config.yaml` — passed.
- Markdown validation — 56 files passed relative-link, code-fence, and whitespace checks; required folder READMEs and stack-page fields are present; `CURRENT.md` is 41 lines.
