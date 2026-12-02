# import-linter

## Purpose

import-linter checks package dependencies against the clean-architecture boundaries.

## Where used

- `backend/pyproject.toml`
- `.github/workflows/ci.yml`
- `backend/src/stockk/`

## How configured

The project root is `stockk`; external packages are included. Contracts cover layer direction, forbidden dependencies, framework placement, and the domain/core boundary.

## Introduced in stage

S1

## Gotchas

Run `uv run lint-imports` from `backend/` after changing imports or adding a package.
