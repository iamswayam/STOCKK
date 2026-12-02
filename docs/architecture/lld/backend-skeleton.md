# Backend Architecture Skeleton

## Package map

| Package | Responsibility | Current S1 contents |
|---|---|---|
| `stockk.domain` | Pure business concepts, invariants, and domain errors | Error base and boundary README |
| `stockk.application` | Use cases, ports, and application errors | Readiness port/use case and error types |
| `stockk.agents` | Future workflow graphs, nodes, and prompts | Package marker and boundary README only |
| `stockk.infrastructure` | Future data, LLM, and persistence adapters | Package marker and boundary README only |
| `stockk.interfaces.api` | FastAPI delivery boundary | Router package and API README |
| `stockk.core` | Shared configuration, structured logging, and request context | Settings and logging helpers |
| `stockk.bootstrap` | Application composition and technical wiring | Settings, logging, middleware, and router wiring |
| `stockk.main` | ASGI entry point | Exposes `app = create_app()` |

## Import rules

| Source | Allowed dependencies | Forbidden dependencies |
|---|---|---|
| Domain | Python standard library | Every other STOCKK package and third-party framework |
| Application | Domain and standard library | Frameworks, agents, infrastructure, interfaces, bootstrap, core |
| Agents | Application, domain, and standard library | Infrastructure, interfaces, core, LangChain |
| Infrastructure | Application, domain, and standard library | Agents and interfaces |
| Interfaces | Application, domain, core, FastAPI, and standard library | Infrastructure and agents |
| Bootstrap | All layers and runtime frameworks | Business logic |
| Core | Standard library, Pydantic, `pydantic-settings`, and `structlog` | Every other STOCKK layer |

`backend/pyproject.toml` enforces layer direction, interface-to-infrastructure separation, framework restrictions, the domain-to-core boundary, and core independence with import-linter.

## Adding a module without breaking boundaries

1. Read the current stage checklist and the relevant LLD before creating a module.
2. Put the module in the layer that owns its responsibility and update that folder's README.
3. Keep ports inward-facing: define them in application and implement them in infrastructure.
4. Wire concrete implementations only in bootstrap; do not make layers import sibling adapters.
5. Add focused tests and run `uv run lint-imports` with the full quality sequence in the engineering workflow.

## Health request flow

```mermaid
flowchart LR
    Client[HTTP client] --> Main[stockk.main:app]
    Main --> Factory[bootstrap.create_app]
    Factory --> Router[interfaces.api.routers.health]
    Router --> Response[200: status healthy]
    Response --> Client
```
