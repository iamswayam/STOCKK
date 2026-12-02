# Backend Development

The Python API lives in `src/stockk/` and currently exposes `GET /health`. Use Python 3.12+ and uv.

## Setup

From the repository root, these commands work in PowerShell and bash:

```shell
cd backend
uv sync
uv run pre-commit install --hook-type pre-commit --hook-type commit-msg
```

## Run and validate

Run the API:

```shell
uv run uvicorn stockk.main:app --reload
```

Run the local quality gates from `backend/`:

```shell
uv sync
uv run ruff check .
uv run ruff check ../scripts
uv run ruff format --check .
uv run ruff format --check ../scripts
uv run mypy src tests
uv run mypy ../scripts/hooks/check_commit_message.py
uv run lint-imports
uv run pytest --cov
```

Before opening a pull request, run all checks above. CI runs the same gates and reports them through the required `ci-gate` status check.

The pre-commit hook formats and checks staged files; its commit-msg hook enforces the repository authorship policy.
