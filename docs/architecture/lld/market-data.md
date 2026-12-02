# Market Data

The S4 market-data slice serves quotes and daily price history through an application-owned port.
The adapter is read-only and tests use fake gateways/providers; only the separately marked live
smoke test contacts Yahoo Finance.

## Flow

```mermaid
sequenceDiagram
    participant HTTP as API router
    participant UC as Application use case
    participant Cache as Cached provider
    participant Throttle as Throttle
    participant Provider as Yahoo provider
    participant Gateway as Yahoo gateway
    HTTP->>UC: instrument and date window
    UC->>Cache: MarketDataProvider call
    Cache->>Cache: check fresh SQLite entry
    alt cache miss or expired
        Cache->>Throttle: delegate
        Throttle->>Provider: serialize, rate limit, retry
        Provider->>Gateway: blocking yfinance call via asyncio.to_thread
        Gateway-->>Provider: plain Python values
        Provider-->>Throttle: domain values with source and retrieval time
        Throttle-->>Cache: Sourced result
        Cache->>Cache: store JSON payload and expiry
    end
    Cache-->>UC: Sourced result
    UC-->>HTTP: result and quote evidence
```

`MarketDataProvider` lives in `application/ports/market_data.py`; `Sourced[T]` carries the value,
`SourceRef`, UTC `retrieved_at`, and `from_cache`. The caller's history `end` date is inclusive;
the Yahoo provider adds one day because yfinance treats its `end` argument as exclusive.

## Components and constraints

| Component | Responsibility |
|---|---|
| `symbols.py` | Map NSE/BSE instruments to provider symbols; Yahoo-specific values stay here. |
| `yahoo_gateway.py` | The only yfinance import; convert DataFrames immediately to plain Python and drop incomplete rows. |
| `yahoo_provider.py` | Build domain values with `Decimal(str(value))`; map no-data and provider failures to safe application errors. |
| `throttle.py` | One concurrent call, configurable minimum interval, exponential backoff with jitter, and rate-limit cooldown. |
| `cache.py` | SQLite WAL cache and serialization owned by infrastructure; blocking operations run with `asyncio.to_thread`. |
| `cached_provider.py` | Fresh-cache hits, misses, and stale-if-error behavior around any provider implementing the port. |

The gateway uses `Ticker.fast_info.last_price` and recent daily history for the previous close and
volume. It does not call `Ticker.info`. Yahoo's fast quote does not provide a reliable market
observation timestamp, so `Quote.as_of` uses the injected UTC clock and means retrieval-time
approximation, not an exchange timestamp. The gateway disables yfinance's default exception
hiding so provider failures can be mapped to safe application errors without its deprecated
`raise_errors` option.

## Cache schema and lifetime

The single `market_data_cache` table has composite primary key `(kind, instrument_key, params)`.
It stores `payload` JSON, `provider`, optional `source_url`, `retrieved_at`, and `expires_at`.
Decimals are encoded as strings. Quote parameters are empty; history parameters are the ISO date
range. Cache read/decode errors are logged and treated as misses.

| Setting | Default | Scope |
|---|---:|---|
| `STOCKK_MARKET_DATA_CACHE_PATH` | `.cache/stockk/market_data.sqlite` | Local SQLite file |
| `STOCKK_QUOTE_TTL_SECONDS` | `60` | Quote entries |
| `STOCKK_HISTORY_TTL_SECONDS` | `21600` | Daily history entries |
| `STOCKK_PROVIDER_MIN_INTERVAL_SECONDS` | `1.0` | Minimum between provider calls |
| `STOCKK_PROVIDER_MAX_RETRIES` | `2` | Retries for transient/rate-limit failures |
| `STOCKK_PROVIDER_COOLDOWN_SECONDS` | `60` | Fail-fast window after rate limiting |

Expired entries remain available for stale-if-error. If the provider raises
`ExternalServiceUnavailableError` (including `ProviderRateLimitedError`), the decorator serves a
stale value when one exists and marks it `from_cache=True`; otherwise it re-raises. `NotFoundError`
is never cached or converted to a stale response.

## Routes and errors

- `GET /api/v1/instruments/{exchange}/{symbol}/quote` returns quote values as decimal strings,
  source evidence metadata, and the cache flag.
- `GET /api/v1/instruments/{exchange}/{symbol}/history?start=YYYY-MM-DD&end=YYYY-MM-DD` returns
  daily bars with inclusive bounds; omitted dates default to the most recent 90 calendar days.
- History requests are limited to five years. No-data maps to 404, invalid input to 422, and
  provider failures/rate limits to safe 503 problem responses.
- `/ready` checks SQLite read/write readiness only. It does not depend on Yahoo availability.

Infrastructure composes `YahooMarketDataProvider -> ThrottledMarketDataProvider ->
CachedMarketDataProvider`; bootstrap stores the final port implementation on application state.
Adding a provider later means implementing the same port and selecting it in bootstrap without
changing use cases, cache, or API schemas.
