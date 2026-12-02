# Backend Tests

Tests are divided into `unit/` for isolated module contracts, `integration/` for HTTP behavior, and
`live/` for explicitly requested external-provider checks. Synthetic XML samples live in `fixtures/`.
The default suite uses fakes and HTTPX's ASGI transport; live tests are deselected by default.
Run the suite from `backend/` with `uv run pytest --cov`.
