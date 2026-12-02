# defusedxml

## Purpose

defusedxml safely parses RSS and Atom XML while rejecting dangerous entity declarations.

## Where used

- `backend/pyproject.toml`
- `backend/src/stockk/infrastructure/news/rss_provider.py`

## How configured

The adapter parses a bounded response of at most 2 MiB and reads only headline, link, publisher,
and publication-time elements for returned values.

## Introduced in stage

S5 as a runtime dependency for public news-feed parsing.

## Gotchas

Malformed or hostile XML makes that feed fail; one failed feed does not prevent results from another
successful feed.
