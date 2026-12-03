# ADR 0007: Evidence-first domain model

## Status

Accepted; partially superseded by [ADR 0009](./0009-optional-evidence-subject.md) for optional market-wide NEWS subjects.

## Context

Research data is incomplete, provider-specific, and time-sensitive. Findings must remain auditable without letting provider schemas, web frameworks, or LLM recommendations become domain concepts. News content must also respect headline/link-only and zero-cost constraints.

## Decision

- Model domain values as frozen, slotted dataclasses validated in `__post_init__`; invalid states raise domain-owned errors.
- Represent money and ratios as finite `Decimal` values; reject floats and bools. Treat currency as INR without a currency field.
- Require timezone-aware UTC datetimes and keep market-calendar conversion outside the domain.
- Build evidence from typed values and `SourceRef`; compute deterministic IDs from kind, provider, subject, UTC `as_of`, and sorted key-value data.
- Keep news headline-and-link-only, and allow findings to express confidence with citations, not buy/sell/hold recommendations.
- Require each report finding to cite included evidence; enforce evidence ID uniqueness and subject consistency, allowing market-wide NEWS evidence.
- Keep provider names, provider-specific symbols, I/O, and third-party packages out of `domain`.

## Consequences

Adapters must normalize provider values to domain types and record source provenance. Agents must cite supplied evidence and state limitations; indicators are computed in code. Reports can be validated without network access, and their evidence IDs remain stable for equal canonical content.
