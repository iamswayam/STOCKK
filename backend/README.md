# Backend Development

The Python API lives in `src/stockk/` and exposes health/readiness plus read-only quote, daily
history, fundamentals, and headline-only news routes. Use Python 3.12+ and uv.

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
| `STOCKK_FUNDAMENTALS_TTL_SECONDS` | `86400` | Fundamentals cache lifetime |
| `STOCKK_NEWS_TTL_SECONDS` | `900` | News cache lifetime |
| `STOCKK_NEWS_FEED_URLS` | `[]` | JSON array of approved RSS/Atom feed URLs; only `http` and `https` |
| `STOCKK_NEWS_HTTP_TIMEOUT_SECONDS` | `10` | Per-request timeout for each configured feed |
| `STOCKK_NEWS_MAX_ITEMS` | `50` | Maximum headlines returned from configured feeds (1–50) |
| `STOCKK_NEWS_USER_AGENT` | `STOCKK/0.1.0 (+https://github.com/iamswayam/STOCKK)` | Identifiable user agent sent to feed hosts |
| `STOCKK_PROVIDER_MIN_INTERVAL_SECONDS` | `1.0` | Minimum time between Yahoo requests |
| `STOCKK_PROVIDER_MAX_RETRIES` | `2` | Retry count for transient/rate-limit failures |
| `STOCKK_PROVIDER_COOLDOWN_SECONDS` | `60` | Fail-fast window after rate limiting |

Settings load once when the application is created. Development defaults to readable console
logs; test and production default to JSON with ISO-8601 UTC timestamps.
Set `STOCKK_NEWS_FEED_URLS` as a JSON list, for example
`["https://example.com/feed.xml","https://example.net/news.rss"]`. It is intentionally empty by
default until a feed's terms permit automated use. Feed URLs are configuration only, never request
parameters. News contains headlines and links only; article bodies are not returned.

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
curl "http://127.0.0.1:8000/api/v1/instruments/NSE/RELIANCE/fundamentals"
curl "http://127.0.0.1:8000/api/v1/instruments/NSE/RELIANCE/news?limit=10"
curl "http://127.0.0.1:8000/api/v1/news?limit=10"
```

In PowerShell:

```powershell
Invoke-RestMethod "http://127.0.0.1:8000/api/v1/instruments/NSE/RELIANCE/quote"
Invoke-RestMethod "http://127.0.0.1:8000/api/v1/instruments/NSE/RELIANCE/history?start=2026-01-01&end=2026-01-31"
Invoke-RestMethod "http://127.0.0.1:8000/api/v1/instruments/NSE/RELIANCE/fundamentals"
Invoke-RestMethod "http://127.0.0.1:8000/api/v1/instruments/NSE/RELIANCE/news?limit=10"
Invoke-RestMethod "http://127.0.0.1:8000/api/v1/news?limit=10"
```

The history end date is inclusive and the maximum range is five years. Yahoo Finance is an
unofficial source; it may rate-limit or change without notice. The cache's local readiness probe
does not check Yahoo or news-feed availability. Fundamentals use retrieval time as `as_of` because
Yahoo does not provide a reliable snapshot date. Missing fundamentals are returned as `null` and
listed in `missing_fields`. `GET /api/v1/news` returns an empty list with `configured: false` when
no feeds are configured; configured feeds that fail still return 503.

## Live data setup

Kotak Neo is optional and disabled by default. Keep the app on the local machine and never expose
it publicly. To enable the read-only live stream, set `STOCKK_BROKER_ENABLED=true` in `backend/.env`
and fill the five empty `KOTAK_*` values from the owner's Trade API account. The app generates
TOTP from the stored secret and retries connection five times; Yahoo remains the delayed fallback.

Use `/api/v1/broker/status` to check connection state, `/api/v1/search?q=RELIANCE` for instruments,
and `/api/v1/stream?symbols=NSE:RELIANCE,NSE:TCS` for server-sent quote events. The live smoke
script starts a second broker session; do not run it while NiftyBot has an open trade:

```shell
uv run python scripts/kotak_smoke.py
```

Run the explicitly live smoke checks manually (each contacts an external source; do not retry):

```shell
uv run pytest -m live tests/live/test_fundamentals_news_smoke.py -q -s
```

The RSS smoke test skips when no terms-approved feed is configured. The older quote smoke test is
separate and should not be rerun unless explicitly requested.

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
uv run pytest -q -x
```

Before opening a pull request, run all checks above. CI runs the same gates and reports them through the required `ci-gate` status check.

The pre-commit hook formats and checks staged files; its commit-msg hook enforces the repository authorship policy.
