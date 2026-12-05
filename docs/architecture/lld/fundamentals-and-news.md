# Fundamentals and News

S5 adds company fundamentals and headline-only news to the existing read-only market-data slice.
Both are application ports returning `Sourced[T]`; provider code stays in infrastructure.

## Fundamentals flow

```mermaid
sequenceDiagram
    participant API
    participant UseCase as GetFundamentals
    participant Cache as SQLite cache
    participant Throttle as Shared Yahoo throttle
    participant Yahoo as Yahoo provider
    participant Gateway as Yahoo gateway
    API->>UseCase: Instrument
    UseCase->>Cache: read fundamentals
    alt fresh entry
        Cache-->>UseCase: Sourced snapshot (from_cache)
    else miss or expired
        Cache->>Throttle: get_fundamentals
        Throttle->>Yahoo: serialized request
        Yahoo->>Gateway: one Ticker.info read
        Gateway-->>Yahoo: plain dict
        Yahoo-->>Cache: normalized snapshot and provenance
        Cache-->>UseCase: Sourced snapshot
    end
    UseCase-->>API: snapshot and FUNDAMENTALS evidence
```

`Ticker.info` is read once per uncached instrument request and cached for 86,400 seconds. Yahoo
does not provide a reliable fundamentals as-of date; `as_of` is the injected UTC retrieval clock
and `period_end` is `None`. Missing keys become `None`; non-finite numeric values make the provider
unavailable; an empty/all-missing response maps to `NotFoundError`.

| Yahoo `Ticker.info` key | Domain metric | Normalization |
|---|---|---|
| `marketCap` | `market_cap` | finite Decimal |
| `trailingPE` | `pe_ratio` | finite Decimal |
| `priceToBook` | `pb_ratio` | finite Decimal |
| `trailingEps` | `eps` | finite Decimal |
| `trailingAnnualDividendYield` / `dividendYield` | `dividend_yield` | prefer the fraction; fallback percentage points divided by 100 |
| `returnOnEquity` | `roe` | provider fraction, retained as fraction |
| `debtToEquity` | `debt_to_equity` | provider percentage points divided by 100 |
| `totalRevenue` | `revenue` | finite Decimal |
| `netIncomeToCommon` | `net_income` | finite Decimal |

Ratios use fractions (`0.12` means 12%); debt-to-equity is a ratio (`0.45` means debt is 45% of
equity). The mapping is covered with synthetic values. In the 2026-12-05 RELIANCE.NS sample,
`trailingAnnualDividendYield` was `0.0`, `dividendYield` was `0.45`, `dividendRate` was `6.0`, and
`currentPrice` was `1341.6`; the annual dividend-to-price ratio was about `0.00447`. The fields
support treating `dividendYield` as percentage points; when the fraction field is zero but the
percentage-point field is nonzero, the latter is normalized and used. ROE remains a provider
fraction and debt-to-equity percentage points are divided by 100.

## News flow

```mermaid
sequenceDiagram
    participant API
    participant UseCase as GetNews
    participant Cache as SQLite cache
    participant RSS as RSSNewsProvider
    participant Feed as Configured feed
    API->>UseCase: optional Instrument, limit
    UseCase->>Cache: read by subject and limit
    alt fresh entry
        Cache-->>UseCase: Sourced headlines
    else miss or expired
        Cache->>RSS: get_news
        RSS->>Feed: bounded HTTP GET
        Feed-->>RSS: RSS or Atom XML
        RSS->>RSS: retain title, link, publisher, and date only
        RSS-->>Cache: sorted, filtered, deduplicated headlines
        Cache-->>UseCase: Sourced headlines
    end
    UseCase-->>API: headline items and NEWS evidence
```

Feed URLs come only from `STOCKK_NEWS_FEED_URLS`, a JSON array in settings; request parameters
cannot choose a feed. `defusedxml` parses RSS 2.0 and simple Atom. HTTPX uses a configured
User-Agent, explicit timeout, at most three redirects, HTTP(S)-only URLs, and a 2 MiB response cap.
Description, summary, and article-body fields are not used in returned values or cache payloads.

Market-wide calls retain `NewsItem.instrument=None` and produce `NEWS` evidence with
`Evidence.subject=None` and the canonical subject token `MARKET`. Instrument calls match a
case-insensitive whole word in the headline against the symbol or known company name, then attach
the requested instrument. Results deduplicate by normalized URL, sort newest first, and respect
the requested limit. No NLP or sentiment is performed.

Each failed feed logs only its host. One successful feed is enough to return available results; if
all feeds fail, the adapter raises `ExternalServiceUnavailableError`. The cache may serve stale
data only for that error class, including provider rate limits; `NotFoundError` is not served stale.
`/ready` probes only the local SQLite cache.

## Cache and throttle

The shared cache-aside helper handles quote, history, fundamentals, and news. Cache kinds are
`quote`, `history`, `fundamentals`, and `news`; news keys also include market/instrument and limit.
Fundamentals Decimals serialize as strings with `None` preserved; news tuples serialize as
headline-only records.

| Cache kind | Default TTL |
|---|---:|
| `quote` | 60 seconds |
| `history` | 21,600 seconds |
| `fundamentals` | 86,400 seconds |
| `news` | 900 seconds |

Quotes, history, and fundamentals share the same `ThrottledMarketDataProvider` instance, so the
minimum interval, retry budget, and cooldown apply across all Yahoo operations. The news provider
has independent HTTP timeouts and never affects Yahoo readiness or request state.

## Feed verification

All feed candidates were fetched once and terms pages checked on 2026-12-03. None is enabled by
default: Mint prohibits automated access; Moneycontrol terms were unavailable; The Hindu and
Economic Times terms pages returned 404; Google News robots rules disallow `/rss`. Details and
URLs are listed in [the provider feed register](../../stack/providers/news-feeds.md).
