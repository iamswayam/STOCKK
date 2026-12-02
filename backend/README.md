# Backend Development

The Python API lives in `src/stockk/` and currently exposes `GET /health`. Use Python 3.12+ and uv.

## Environment

Copy `.env.example` to `.env` for local settings. `.env` is ignored by Git; never commit secrets.
All supported variables use the `STOCKK_` prefix:

| Variable | Default | Description |
|---|---|---|
| `STOCKK_APP_NAME` | `STOCKK` | Application name shown by the API |
| `STOCKK_ENVIRONMENT` | `development` | One of `development`, `test`, or `production` |
| `STOCKK_LOG_LEVEL` | `INFO` | Standard-library logging level |
| `STOCKK_LOG_FORMAT` | `console` in development; `json` otherwise | Structured log renderer |

Settings load once when the application is created. Development defaults to readable console
logs; test and production default to JSON with ISO-8601 UTC timestamps.

Create the local file from `backend/` with `Copy-Item .env.example .env` in PowerShell or
`cp .env.example .env` in bash.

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
