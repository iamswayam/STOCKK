# mypy

## Purpose

mypy enforces strict static type checking for backend source and tests.

## Where used

- `backend/pyproject.toml`
- `.github/workflows/ci.yml`
- `backend/src/stockk/`
- `backend/tests/`
- `scripts/hooks/check_commit_message.py`

## How configured

`[tool.mypy]` enables `strict = true` with Python 3.12 and the `src` import path. CI checks backend source/tests and the repository hook script separately.

## Introduced in stage

S1

## Gotchas

No Pydantic plugin is enabled; typed domain behavior is introduced in later stages.
