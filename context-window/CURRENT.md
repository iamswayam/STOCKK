# Current Project Snapshot

## Project one-liner
Evidence-driven research intelligence for Indian equity markets.

## Current stage and status
S1 Architecture skeleton, tooling, and CI — implemented and locally verified on `feat/s1-architecture-skeleton`; PR pending.

## Architecture in 5 lines
- Interfaces and agents depend inward on the application layer.
- Application use cases depend on the pure-Python domain.
- Infrastructure implements application ports; agents and infrastructure are independent siblings.
- LangGraph is reserved for agents/bootstrap; LangChain is reserved for infrastructure.
- Bootstrap composes the API; domain may not import core or framework packages.

## What exists
- `stockk.main` exposes an app created by `bootstrap.create_app()`; `/health` is a router.
- Empty boundary packages, package READMEs, and the backend skeleton LLD are in place.
- Ruff, strict mypy, pytest (90% minimum), import-linter, pre-commit, and CI are configured.
- The commit-message policy is checked locally and in pull-request CI.

## What does not exist yet
- Business use cases, domain entities, adapters, agent graphs, configuration, or persistence.
- LLM and market-data integrations; removed packages remain planned by stage in the stack index.
- Investment advice or order execution.

## Key decisions
- Direct runtime dependencies are only FastAPI and Uvicorn; HTTPX is development-only for tests.
- Import-linter enforces layer direction and framework boundaries; coverage fails below 90%.
- The repository owner is the sole commit author; no attribution trailers are permitted.

## Next step
After S1 merges, start S2 core configuration, logging, errors, request IDs, and readiness.

## Pointers
- [Stage checklist](../docs/checklist/v1-checklist.md)
- [Backend skeleton LLD](../docs/architecture/lld/backend-skeleton.md)
- [Clean architecture HLD](../docs/architecture/hld/02-clean-architecture.md)
- [Technology stack](../docs/stack/README.md)
- [Engineering workflow](../docs/engineering/workflow.md)
- [S1 architecture decisions](../docs/architecture/adr/0003-tooling-and-quality-gates.md)
