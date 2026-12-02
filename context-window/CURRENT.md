# Current Project Snapshot

## Project one-liner
Evidence-driven research intelligence for Indian equity markets.

## Current stage and status
S0 Foundation — documentation and governance established; implementation remains at the starter API.

## Architecture in 5 lines
- Interfaces and agents call the application layer.
- Application use cases depend inward on the domain.
- Infrastructure implements application ports and owns external integrations.
- LangGraph is limited to `agents/`; LangChain is limited to `infrastructure/`.
- Bootstrap wires the layers; evidence flows from sources through research to API responses.

## What exists
- `backend/src/stockk/main.py` exposes a FastAPI `/health` endpoint.
- Backend uses a `src/` layout and has a `pyproject.toml` and `uv.lock`.
- No research or market-data application capability is implemented yet.

## What does not exist yet
- Domain models, application use cases, ports, adapters, agents, persistence, or a composition root.
- CI and the S1 architecture/tooling contracts.
- Market research, investment guidance, or order execution.

## Key decisions
- Use clean architecture with framework-independent domain and application layers.
- Keep agent orchestration in `agents/` and LLM integration in `infrastructure/`.
- Preserve an append-only stage log alongside this replaceable snapshot.

## Next step
Start S1 from `docs/checklist/v1-checklist.md`; add the architecture skeleton, tooling, and CI only.

## Pointers
- [Stage checklist](../docs/checklist/v1-checklist.md)
- [System overview](../docs/architecture/hld/01-system-overview.md)
- [Clean architecture](../docs/architecture/hld/02-clean-architecture.md)
- [Engineering workflow](../docs/engineering/workflow.md)
- [Context-window protocol](README.md)
