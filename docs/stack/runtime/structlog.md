# structlog

## Purpose

Provides structured application logs and a consistent renderer for standard-library log records.

## Where used

- `backend/pyproject.toml`
- `backend/src/stockk/core/logging.py`
- `backend/src/stockk/core/context.py`
- `backend/src/stockk/interfaces/api/middleware.py`
- `backend/src/stockk/interfaces/api/errors.py`

## How configured

Bootstrap selects JSON outside development and console output in development. Shared processors add request context, level, logger name, and ISO-8601 UTC timestamps; `ProcessorFormatter` handles stdlib records.

## Introduced in stage

S2.

## Gotchas

Keep request IDs in contextvars and clear them after each request. Never log secrets or request bodies; access logs exclude query strings.
