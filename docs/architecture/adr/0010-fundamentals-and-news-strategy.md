# ADR 0010: Fundamentals and news strategy

## Status

Accepted

## Context

S5 adds financial snapshots and news without LLMs, agents, or durable persistence. Provider data is
incomplete, time-sensitive, subject to rate limits, and may have restrictive use terms.

## Decision

- Add application-owned fundamentals and news ports returning the existing `Sourced[T]` contract.
- Read Yahoo `Ticker.info` once per uncached instrument, normalize the nine selected metrics to
  finite `Decimal` values, cache them for one day, and use the injected clock because Yahoo has no
  reliable snapshot date.
- Keep dividend yield and return on equity as fractions; normalize Yahoo debt-to-equity percentage
  points into a ratio. The installed-version sample and values are documented in the S5 LLD.
- Add a settings-only RSS/Atom adapter that returns headlines, links, publisher, and UTC dates only.
  It applies deterministic whole-word matching, URL deduplication, newest-first order, and a limit.
- Require publisher terms to permit automated retrieval before a feed is enabled. Keep the default
  feed list empty because no evaluated candidate's permission was confirmed; do not enable Google
  News because its robots rules disallow the RSS path.
- Reuse one cache-aside/stale-if-error helper for market data, fundamentals, and news. Share one
  Yahoo throttle across quote, history, and fundamentals. Keep all external sources out of readiness.

## Consequences

Fundamentals and headlines share existing provenance and error contracts while remaining replaceable.
Missing or stale data is reported honestly; market-wide NEWS uses an optional evidence subject. News
requests return 503 until a terms-approved feed is configured, and no article body is stored or sent.
