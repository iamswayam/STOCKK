# STOCKK Changelog

This log records product capabilities in plain English.
Newest versions appear first; open a feature link for details.
Limits and missing data are stated rather than hidden.

## v0.12.0 — Ask the agent · 2026-12-07, IST · A2

> The right rail now includes a session Ask panel with cited research answers.
- Decimal-written comparisons and grouped fundamentals facts make evidence easier to quote accurately.
- One model decision can run up to three distinct tools concurrently; temporary provider failures cool down for 60 seconds.
- The panel supports cancellation, evidence details, daily usage, and up to ten in-memory answers per stock.
- Browser verification uses fixtures only; real model answers were not checked.

## v0.11.0 — The research agent · 2026-12-06, IST · Stages S6-S7

> The backend can answer instrument research questions with deterministic tools and cited evidence.
- Gemini and Groq use direct REST requests with bounded calls, daily quotas, and memory caching.
- Invalid citations get one repair attempt; unresolved answers return evidence without findings.
- The broker stays disabled; no trading tools, advice, or price targets are provided.

## v0.10.0 — Headlines · 2026-12-05, IST · Stage N1

> GDELT DOC 2.0 now provides India-focused company and market headlines, links only.
- Requests are limited to English sources from India and the previous three days.
- Headlines are deduplicated, newest-first, throttled, and cached for 15 minutes with stale-if-error.
- The headlines rail credits the GDELT Project; the broker remains disabled.

## v0.9.0 — Candles · 2026-12-05, IST · Stage C1

> Daily candlesticks and volume add an interactive view of price history.
- Candles or close line, with 1M, 3M, 6M, 1Y, and 5Y ranges.
- Only non-delayed Kotak ticks update the selected day's candle; live updates were not browser-verified.
- Lightweight Charts is lazy-loaded and includes its required attribution and license.

## v0.8.0 — Technicals and a newspaper look · 2026-12-05, IST · Stage T1

> Daily technical indicators and company fundamentals now sit beside headlines in the local terminal.
- Decimal-only SMA, EMA, MACD, RSI, Bollinger, ATR, and range values include source evidence IDs.
- Technicals and fundamentals load on demand; headlines switch between one company and the market.
- Financial statement totals display in crores; fractional ROE and yield display as percentages.
- Dividend yield is normalized to a fraction, and company news explains when no feeds are enabled.
- Source Serif 4 replaces the sans font; responsive panels fit desktop, tablet, and mobile.

## v0.7.0 — A live terminal · 2026-12-04, IST · Stage L2

> A local Preact terminal combines watchlists, streaming quotes, and daily closing history.
- Search NSE/BSE instruments, save a 20-symbol watchlist, and switch themes.
- Kotak timestamps are normalized from IST to UTC; SSE changes are rounded to two decimals.
- The UI uses a local backend proxy and displays Yahoo quotes as delayed when Kotak is unavailable.
- Research and education only; no order placement or investment advice.

## v0.6.0 — Read-only live market data · 2026-12-04, IST · Stage L1

> You can search NSE/BSE instruments and stream prices locally, with delayed Yahoo fallback.
- Kotak Neo login and market-data streaming are optional; disabled by default and read-only.
- Symbol search uses a daily cached scrip master; SSE marks each tick's source and delay.
- No-feed market news now returns an empty list and `configured: false`.
- Live login was not tested; the owner must run the smoke script during market hours.

## v0.5.0 — Company facts and market headlines · 2026-12-03, IST · Stage 5 (PR #5)

> You can request selected company figures and recent headlines, when an approved news source is configured.

**What you can do now**
- You can view company financial figures and request company-specific or market-wide headlines. → [Company facts](features/backend/data/fundamentals.md) · [Market headlines](features/backend/data/market-news.md)

**New**
- **Company facts** — View selected financial figures with missing values clearly marked. → [Company facts](features/backend/data/fundamentals.md)
- **Market headlines** — Request recent headlines by company or across the market, with source links. → [Market headlines](features/backend/data/market-news.md)

**Improved**
- **Source notes** — Market-wide headlines can now be cited without attaching them to a company. → [Source notes](features/backend/research/evidence-records.md)
- **Saved results** — Repeat requests can reuse saved company figures and headlines. → [Saved results](features/backend/data/smart-caching.md)
- **Source protection** — All Yahoo requests now share one safety limit. → [Source protection](features/backend/data/rate-limit-protection.md)
- **Settings** — You can configure how long new figures and headlines are reused. → [Settings](features/backend/foundation/settings.md)

**Good to know**
- News includes titles and links only. No evaluated feed met the terms check for default use. → [Market headlines](features/backend/data/market-news.md)
- Yahoo does not provide a reliable date for its fundamentals snapshot; values may be missing or delayed. → [Company facts](features/backend/data/fundamentals.md)

## v0.4.0 — Live prices and history · 2026-12-03, IST · Stage 4 (PR #4)

> You can look up a company's latest available price and its recent daily price history.

**What you can do now**
- You can request read-only prices and daily history for NSE and BSE instruments. → [Live quotes](features/backend/data/live-quotes.md) · [Price history](features/backend/data/price-history.md)

**New**
- **Live quotes** — View a recent price, its previous close, and trading volume. → [Live quotes](features/backend/data/live-quotes.md)
- **Price history** — Review daily prices over a chosen date range. → [Price history](features/backend/data/price-history.md)

**Improved**
- **Saved results** — Recent prices and history can be reused, including older results during a temporary source outage. → [Saved results](features/backend/data/smart-caching.md)
- **Source protection** — Requests are spaced out and paused after a source rate limit. → [Source protection](features/backend/data/rate-limit-protection.md)
- **Settings** — Price and history retention can be adjusted. → [Settings](features/backend/foundation/settings.md)

**Good to know**
- Yahoo Finance is unofficial and may delay, omit, or limit data. → [Live quotes](features/backend/data/live-quotes.md)
- Prices are for research only; STOCKK does not place orders or give investment advice. → [Live quotes](features/backend/data/live-quotes.md)

## v0.3.0 — Research data with traceable sources · 2026-12-03, IST · Stage 3 (PR #3)

> STOCKK can represent company facts and research statements with links to their supporting information.

**New**
- **Trusted data types** — Company, price, financial, and headline values have clear shapes. → [Trusted data types](features/backend/research/trusted-data-types.md)
- **Source notes** — Facts can carry their source and a stable reference for later checking. → [Source notes](features/backend/research/evidence-records.md)
- **Research records** — Findings can refer only to information included with the report. → [Research records](features/backend/research/research-reports.md)

**Good to know**
- These records do not yet create or display a finished research report. → [Research records](features/backend/research/research-reports.md)
- News records contain headlines and links, not article text. → [Source notes](features/backend/research/evidence-records.md)

## v0.2.0 — Clearer service status and errors · 2026-12-03, IST · Stage 2 (PR #2)

> You can check whether the service is ready and receive a clear request reference when something fails.

**What you can do now**
- You can check basic service health and local readiness. → [Health and readiness](features/backend/api/health-and-readiness.md)

**New**
- **Health and readiness** — Separate checks show whether the service responds and its local dependencies are ready. → [Health and readiness](features/backend/api/health-and-readiness.md)
- **Request tracking** — A request reference is returned so a problem can be followed through logs. → [Request tracking](features/backend/api/request-tracking.md)
- **Friendly errors** — Failures use a consistent response without exposing private details. → [Friendly errors](features/backend/api/friendly-errors.md)
- **Settings** — You can configure the service environment and logging behavior. → [Settings](features/backend/foundation/settings.md)
- **Logging** — Service events are recorded in structured, readable form. → [Logging](features/backend/foundation/logging.md)

**Improved**
- **Work rules** — The project records a zero-cost rule for external services. → [Work rules](features/engineering/work-rules.md)

## v0.1.0 — A stronger engineering foundation · 2026-12-03, IST · Stage 1 (PR #1)

> The project now has automatic checks that help keep changes consistent and dependable.

**New**
- **Architecture guardrails** — Clear boundaries help keep the core independent from web and provider tools. → [Architecture guardrails](features/engineering/architecture-guardrails.md)
- **Automated checks** — Changes are checked for style, types, tests, and dependency boundaries. → [Automated checks](features/engineering/automated-checks.md)

**Improved**
- **Work rules** — Stage branches and owner-only commits are part of the project workflow. → [Work rules](features/engineering/work-rules.md)

**Good to know**
- These checks improve the development process; they do not add market research features by themselves. → [Automated checks](features/engineering/automated-checks.md)

## v0.0.1 — A starting point for STOCKK · 2026-12-02, IST · Stage 0 (direct commit)

> You can check whether the initial service responds.

**What you can do now**
- You can call the basic health check. → [Health and readiness](features/backend/api/health-and-readiness.md)

**New**
- **Health and readiness** — The initial service has a simple response check. → [Health and readiness](features/backend/api/health-and-readiness.md)
- **Project notes** — A short handoff explains the current stage and what comes next. → [Project notes](features/engineering/ai-memory.md)
- **Project documents** — The project starts with a staged plan and design notes. → [Project documents](features/engineering/project-docs.md)
- **Work rules** — The stages are kept separate so each change stays focused. → [Work rules](features/engineering/work-rules.md)
- **Architecture guardrails** — The project begins with clear boundaries for future code. → [Architecture guardrails](features/engineering/architecture-guardrails.md)

**Good to know**
- The service initially provides only a health check; market data and research are added in later stages. → [Health and readiness](features/backend/api/health-and-readiness.md)
