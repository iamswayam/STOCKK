# FastAPI and Uvicorn

## Purpose

FastAPI serves the HTTP API; Uvicorn runs the ASGI application in development and production environments.

## Where used

- `backend/pyproject.toml`
- `backend/src/stockk/bootstrap/app.py`
- `backend/src/stockk/interfaces/api/routers/health.py`
- `backend/src/stockk/main.py`

## How configured

Both are the only direct runtime dependencies. Bootstrap creates the FastAPI application and registers API routers; `main.py` exposes the ASGI app.

## Introduced in stage

S0 for the health endpoint; S1 for the factory/router boundary.

## Gotchas

Keep route behavior in interface routers and application wiring in bootstrap. Do not import FastAPI from domain or application.
