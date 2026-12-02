# ADR 0003: Tooling and Quality Gates

## Status

Accepted

## Context

The backend needs reproducible dependencies, early feedback on style and types, tested HTTP behavior, and executable architecture boundaries. The initial manifest declared several technologies not used by the implemented health endpoint.

## Decision

Use uv with a committed lockfile; Ruff for linting and formatting; strict mypy; pytest with a 90% coverage floor; import-linter for dependency contracts; pre-commit for local checks; and GitHub Actions with one required `ci-gate`. Keep runtime dependencies to FastAPI and Uvicorn. Move HTTPX to development dependencies for `TestClient`, and list other removed runtime packages in the stack index with their intended stage.

## Consequences

- Local and CI dependency resolution is reproducible.
- New layer violations, type errors, lint findings, and insufficient coverage fail checks.
- S1 does not install or introduce future adapters, agent frameworks, database libraries, or configuration frameworks as runtime dependencies.
- Planned dependencies remain visible without being installed prematurely.
