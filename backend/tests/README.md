# Backend Tests

Tests are divided into `unit/` for isolated module contracts and `integration/` for HTTP behavior.
Shared integration fixtures use HTTPX's ASGI transport; all tests remain local and deterministic.
Run the suite from `backend/` with `uv run pytest --cov`.
