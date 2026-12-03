# Repository Scripts

This folder contains small repository-maintenance scripts used by local hooks and CI.

Scripts must remain deterministic, dependency-free, and scoped to their documented task.

- [`export_openapi.py`](./export_openapi.py) writes a stable OpenAPI snapshot from the backend app.
- [`hooks/`](./hooks/README.md) contains local commit-policy checks.
