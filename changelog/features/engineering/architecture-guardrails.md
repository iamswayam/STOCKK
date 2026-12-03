# Architecture guardrails
Status: Active · Since: v0.0.1 · Last changed: v0.1.0

## What it does
The core rules for company and research information stay separate from web and provider tools.
Automatic boundary checks help keep these parts from becoming tangled.

## Why it matters
The central rules can remain understandable if outside tools change.

## Limits
Boundaries help organize the software but do not add market features on their own.

## History
| Version | What changed |
|---|---|
| v0.0.1 | Chose a layered architecture for the project. |
| v0.1.0 | Added automatic checks for forbidden dependencies. |

## Related
[Automated checks](./automated-checks.md) · [Trusted data types](../backend/research/trusted-data-types.md)

For engineers: [Clean architecture ADR](../../../docs/architecture/adr/0001-clean-architecture.md)
