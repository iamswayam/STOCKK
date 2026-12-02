# uv

## Purpose

uv resolves and synchronizes backend dependencies and builds the src-layout package.

## Where used

- `backend/pyproject.toml`
- `backend/uv.lock`
- `.github/workflows/ci.yml`

## How configured

The backend project and build backend are configured in `pyproject.toml`; the committed lockfile is checked in CI with `uv sync --locked`.

## Introduced in stage

S0; S1 adds the explicit src-layout build configuration and CI lock enforcement.

## Gotchas

Run uv commands from `backend/`. Commit `uv.lock` whenever project dependency declarations change.
