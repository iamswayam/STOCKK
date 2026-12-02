# Clean Architecture

STOCKK keeps business rules independent from web and provider frameworks. The backend now includes core API foundations and a pure domain model; provider adapters and research workflows remain future work.

## Layers

| Layer | Responsibility | May depend on |
|---|---|---|
| Domain | Immutable market/news values, evidence provenance, and evidence-backed findings/reports | Python standard library and domain modules only |
| Application | Use cases and ports for data, LLM, and persistence needs | Domain |
| Agents | Workflow orchestration and bounded tool selection | Application and domain contracts |
| Infrastructure | Provider, database, cache, and LLM adapters | Application ports and domain types |
| Interfaces | HTTP/API boundary, input validation, and problem-details mapping | Application/domain contracts, shared core, FastAPI |
| Bootstrap | Composition root and runtime wiring | Concrete implementations of the layers |

## Dependency rule

Dependencies point inward: `domain <- application <- agents/infrastructure/interfaces`. The bootstrap is the composition root and constructs concrete adapters, use cases, agents, and interfaces. Inner layers must not import outer frameworks.

Domain errors belong in `domain/errors.py`, application errors in `application/errors.py`, and HTTP problem mapping only in `interfaces/api/errors.py`; inner errors do not depend on HTTP.

Domain objects enforce their invariants at construction. Evidence IDs are deterministic, and a research report cannot contain uncited finding references or unrelated non-news evidence.

```mermaid
flowchart LR
    Interfaces[Interfaces] --> Application[Application]
    Agents[Agents] --> Application
    Application --> Domain[Domain]
    Infrastructure[Infrastructure] --> Application
    Infrastructure --> Domain
    Bootstrap[Bootstrap / composition root] -. wires .-> Interfaces
    Bootstrap -. wires .-> Agents
    Bootstrap -. wires .-> Infrastructure
    Bootstrap -. wires .-> Application
```

## Framework placement

- **LangGraph** belongs only in `agents/`, where it coordinates bounded workflows.
- **LangChain** belongs only in `infrastructure/`, behind application-owned LLM ports.
- Domain and application code must not import FastAPI, LangChain, or LangGraph.
- Import-linter contracts enforce these boundaries from S1 onward.

## Evidence flow

Infrastructure adapters retrieve source material and provenance, then map it into application/domain evidence types. Application use cases pass evidence to agents; agents may synthesize only from supplied evidence and retain source references. Interfaces serialize the resulting report and its evidence references for the user. An LLM can interpret supplied evidence but does not become an evidence source.
