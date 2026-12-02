# Current Project Snapshot

## Project one-liner
Evidence-driven research intelligence for Indian equity markets.

## Current stage and status
S2 Core foundations — implemented and locally verified on `feat/s2-core`; PR not yet opened.

## Architecture in 5 lines
- Interfaces and agents depend inward on application; application depends on the pure-Python domain.
- Infrastructure implements application ports; agents and infrastructure remain independent siblings.
- Core owns technical plumbing and imports no other STOCKK layer.
- Bootstrap creates settings once, configures logging, and composes the API.
- LangGraph belongs in agents/bootstrap; LangChain belongs in infrastructure.

## What exists
- Immutable `STOCKK_` settings, structured logging, request-ID middleware, and correlated access/error logs.
- Domain/application error hierarchies with safe RFC 9457 API responses.
- `/health` retains its existing response; `/ready` reports injected probes (empty in S2).
- Ruff, strict mypy, pytest with a 90% coverage floor, import-linter, pre-commit, and CI policy gates.
- Zero-cost provider policy and a registry of planned free-tier integrations.

## What does not exist yet
- Domain entities, market-data/fundamentals/news adapters, LLM integrations, agents, or persistence.
- Business routes; future routes belong under `/api/v1`.
- Investment advice or order execution.

## Key decisions
- Settings are immutable and created once at bootstrap; core is layer-independent.
- Errors stay in the layer that raises them; HTTP mapping belongs only to the API.
- Providers must be free-tier, replaceable, port-backed, and tested with fakes or recorded fixtures.

## Next step
Open the S2 pull request; after it merges, start S3 domain models from the checklist.

## Pointers
- [Stage checklist](../docs/checklist/v1-checklist.md)
- [Core and API foundations LLD](../docs/architecture/lld/core-and-api-foundations.md)
- [Clean architecture HLD](../docs/architecture/hld/02-clean-architecture.md)
- [Technology stack](../docs/stack/README.md)
- [Provider registry](../docs/stack/providers/README.md)
- [Engineering workflow](../docs/engineering/workflow.md)
- [S2 decisions](../docs/architecture/adr/0005-config-logging-errors.md)
- [Zero-cost policy](../docs/architecture/adr/0006-zero-cost-policy.md)
