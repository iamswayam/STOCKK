# ADR 0006: Zero-cost provider policy

## Status

Accepted

## Context

STOCKK must remain usable without paid services, billing accounts, credit cards, or trials that convert to paid plans. Provider free tiers and terms can change without notice, and integrations must not make tests depend on live services.

## Decision

- Use free-tier providers only; every external provider is behind a port in `application/ports` and can be replaced.
- Free-tier credentials come only from environment variables and are never committed. Tests use fakes and recorded fixtures; they never call real external services.
- S6 will add a multi-provider LLM fallback chain with a per-run request budget.
- S4 will use yfinance behind a market-data port with caching and throttling.
- Compute indicators in code; use the LLM only for reasoning.
- Treat provider limits and terms as changeable; verify them before each integration and keep adapters replaceable.

## Consequences

The provider registry records candidate services and current verification needs, not approval to integrate them. No paid dependency or provider credential is added by this policy. Adapter boundaries and deterministic tests are required as providers are introduced.
