# Integration Tests

Integration tests exercise the HTTP boundary through HTTPX's ASGI transport.
Cover market-data, fundamentals, and headline-only news routes with fake providers and problem responses.
Request IDs, validation, liveness, and readiness are tested without network access.
