# Core and API Foundations

## Configuration flow

`Settings` uses the `STOCKK_` environment prefix and reads `backend/.env` when present. `get_settings()` caches the immutable object; bootstrap resolves it once, configures logging, stores it on `app.state`, and API dependencies expose it to routes. Core has no imports from other STOCKK layers.

## Logging and request IDs

Bootstrap configures structlog with an ISO-8601 UTC timestamp, level, logger, and event. Its processor formatter handles stdlib records, including Uvicorn and FastAPI. Uvicorn's duplicate access logger is suppressed so the pure-ASGI middleware is the sole access logger. It validates or creates `X-Request-ID`, binds it to contextvars, logs method/path/status/duration without query strings, returns the ID header, and clears context.

## Error mapping

| Error source | HTTP status | Stable code | Public detail |
|---|---:|---|---|
| `DomainError` | 422 | `domain_error` | Safe domain message |
| `NotFoundError` | 404 | `not_found` | Resource not found |
| `ExternalServiceUnavailableError` | 503 | `external_service_unavailable` | Service temporarily unavailable |
| Request validation | 422 | `request_validation_error` | Sanitized field names only |
| Starlette `HTTPException` | Original status | `http_<status>` | Standard status phrase |
| Unhandled exception | 500 | `internal_error` | Generic message; full exception only in correlated logs |

`interfaces/api/errors.py` maps these to `application/problem+json`. Domain and application modules do not import HTTP types.

## Readiness flow

Bootstrap supplies the readiness probes; the S2 list is empty. The application use case runs each probe and returns an overall result with per-probe `ok` or `fail` status. The API returns `200 ready` when all checks pass and `503 not_ready` otherwise, without exception text.

```mermaid
sequenceDiagram
    participant Client
    participant Middleware as Request ID middleware
    participant Router as API router
    participant UseCase as Readiness use case
    participant Probe as Injected probes
    Client->>Middleware: GET /ready + optional X-Request-ID
    Middleware->>Router: Bind request_id and continue
    Router->>UseCase: Check configured probes
    UseCase->>Probe: Run each async check
    Probe-->>UseCase: Success or failure
    UseCase-->>Router: Overall and per-probe statuses
    Router-->>Middleware: 200 ready or 503 not_ready
    Middleware-->>Client: Problem-safe status body + X-Request-ID
```
