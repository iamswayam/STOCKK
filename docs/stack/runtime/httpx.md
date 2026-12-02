# HTTPX

## Purpose

HTTPX provides asynchronous HTTP requests for the configured RSS/Atom news adapter.

## Where used

- `backend/pyproject.toml`
- `backend/src/stockk/infrastructure/news/rss_provider.py`
- Offline tests use `httpx.MockTransport` without opening sockets.

## How configured

The adapter uses an explicit timeout, an identifying STOCKK user agent, at most three redirects,
and a 2 MiB response limit. Feed URLs come only from `STOCKK_NEWS_FEED_URLS`.

## Introduced in stage

S1 as a development-only ASGI test transport; moved to runtime and used by the news adapter in S5.

## Gotchas

HTTPX is imported by application source only inside `stockk.infrastructure`. Tests must use mock
transports; live requests are marked and manually invoked.
