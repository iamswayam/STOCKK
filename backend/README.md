# Backend Development

The Python API lives in `src/stockk/` and exposes health/readiness plus read-only quote and daily
history routes. Use Python 3.12+ and uv.

## Environment

Copy `.env.example` to `.env` for local settings. `.env` is ignored by Git; never commit secrets.
All supported variables use the `STOCKK_` prefix:

| Variable | Default | Description |
|---|---|---|
| `STOCKK_APP_NAME` | `STOCKK` | Application name shown by the API |
| `STOCKK_ENVIRONMENT` | `development` | One of `development`, `test`, or `production` |
| `STOCKK_LOG_LEVEL` | `INFO` | Standard-library logging level |
| `STOCKK_LOG_FORMAT` | `console` in development; `json` otherwise | Structured log renderer |
| `STOCKK_MARKET_DATA_CACHE_PATH` | `.cache/stockk/market_data.sqlite` | Local SQLite cache path |
| `STOCKK_QUOTE_TTL_SECONDS` | `60` | Quote cache lifetime |
| `STOCKK_HISTORY_TTL_SECONDS` | `21600` | Daily-history cache lifetime |
| `STOCKK_PROVIDER_MIN_INTERVAL_SECONDS` | `1.0` | Minimum time between Yahoo requests |
| `STOCKK_PROVIDER_MAX_RETRIES` | `2` | Retry count for transient/rate-limit failures |
| `STOCKK_PROVIDER_COOLDOWN_SECONDS` | `60` | Fail-fast window after rate limiting |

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

Market-data reads are available at:

```shell
curl "http://127.0.0.1:8000/api/v1/instruments/NSE/RELIANCE/quote"
curl "http://127.0.0.1:8000/api/v1/instruments/NSE/RELIANCE/history?start=2026-01-01&end=2026-01-31"
```

In PowerShell:

```powershell
Invoke-RestMethod "http://127.0.0.1:8000/api/v1/instruments/NSE/RELIANCE/quote"
Invoke-RestMethod "http://127.0.0.1:8000/api/v1/instruments/NSE/RELIANCE/history?start=2026-01-01&end=2026-01-31"
```

The history end date is inclusive and the maximum range is five years. Yahoo Finance is an
unofficial source; it may rate-limit or change without notice. The cache's local readiness probe
does not check Yahoo availability.

Run the one explicitly live provider smoke test manually (this makes an external request):

```shell
uv run pytest -m live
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
