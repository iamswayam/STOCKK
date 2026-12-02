# ADR 0008: Market data strategy

## Status

Accepted

## Context

S4 needs read-only quotes and daily price history while keeping application/domain code independent
of a free third-party source. Provider limits, data availability, and terms can change, and the
default test suite must remain offline.

## Decision

- Define `MarketDataProvider` and immutable `Sourced[T]` in the application layer; retain source,
  retrieval time, and cache provenance with every returned value.
- Implement Yahoo Finance through one infrastructure gateway and a replaceable provider adapter.
  yfinance is unofficial access that may break; verify current Yahoo terms and use it only for
  personal/educational research, not redistribution or trading.
- Serialize provider calls through an async throttle with a concurrency cap, minimum interval,
  bounded transient/rate-limit retries, jitter, and cooldown.
- Cache quotes and daily history in stdlib SQLite with configurable TTLs and stale-if-error. Do not
  make readiness depend on Yahoo; probe the local cache only.
- Treat the caller's history end date as inclusive and cap history windows at five years.
- Keep provider-specific symbols and serialization inside infrastructure. Keep tests offline by
  default; allow only a manually invoked marked smoke test to contact Yahoo.

## Consequences

Provider implementations can be replaced without changing use cases or HTTP contracts. Cached
values retain their original source and retrieval time, including stale values. Quote observation
time is approximate because yfinance fast quote data has no reliable timestamp; S4 uses the
injected UTC clock and documents the limitation. Free-source availability is not a service-level
guarantee, and this integration adds no paid service or credential requirement.
