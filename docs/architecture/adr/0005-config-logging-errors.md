# ADR 0005: Configuration, logging, and error placement

## Status

Accepted

## Context

S2 needs shared technical settings, consistent structured logs and request correlation, errors that remain independent of HTTP, and operational readiness checks. Configuration must be created once at the composition root, while provider integrations remain outside this stage.

## Decision

- `stockk.core` owns configuration, structured logging, and request context, and imports no other STOCKK layer.
- Errors live where they are raised: `DomainError` in `domain/errors.py`; `ApplicationError`, `NotFoundError`, and `ExternalServiceUnavailableError` in `application/errors.py`.
- HTTP error mapping lives only in `interfaces/api/errors.py` and returns RFC 9457 problem details.
- Bootstrap creates immutable `Settings` once, configures logging, stores settings on `app.state`, and exposes them through an API dependency.
- Operational endpoints remain at `/health` and `/ready`; future business routes use `/api/v1`.

## Consequences

Domain and application errors do not depend on HTTP. The API owns status codes and safe problem responses. Request IDs are bound to structured logging context and returned on responses. Readiness is an application use case over injected probes; S2 composes an empty probe list.
