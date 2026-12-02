# ADR 0001: Clean Architecture and Import Boundaries

## Status

Accepted

## Context

STOCKK needs to integrate market-data, language-model, and API frameworks without coupling its business rules to replaceable technologies. Agent workflows also need constrained access to application capabilities.

## Decision

Use domain, application, agents, infrastructure, interfaces, and bootstrap boundaries. Dependencies point inward: `domain <- application <- agents/infrastructure/interfaces`; bootstrap wires concrete components. Keep domain and application framework-agnostic, LangGraph only in `agents/`, and LangChain only in `infrastructure/`. Import-linter contracts enforce these rules from S1 onward.

## Consequences

- Business rules and use cases can be tested independently of external services.
- Adapters can be replaced while preserving application-owned ports.
- Architecture contracts become an explicit S1 tooling deliverable.
- Modules must not bypass the dependency rule for convenience.
