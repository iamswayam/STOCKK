# pytest

## Purpose

pytest runs backend unit and HTTP integration tests with coverage enforcement.

## Where used

- `backend/pyproject.toml`
- `backend/tests/`
- `.github/workflows/ci.yml`

## How configured

Tests live under `tests/`; strict config and marker checks are enabled. Coverage measures `stockk` and fails below 90%.

## Introduced in stage

S1

## Gotchas

The coverage gate applies to the complete package. Add tests for every new behavior and keep infrastructure-dependent tests deterministic.
