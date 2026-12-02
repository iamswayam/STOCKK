# Core

Provides shared settings, structured logging, and request context.
Allowed imports: Python standard library, Pydantic (transitive), `pydantic-settings`, and `structlog`.
Forbidden imports: every other STOCKK layer; outer layers may depend on core.
