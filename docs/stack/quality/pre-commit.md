# pre-commit

## Purpose

pre-commit runs fast formatting, file hygiene, and commit-message checks locally.

## Where used

- `.pre-commit-config.yaml`
- `scripts/hooks/check_commit_message.py`
- `backend/README.md`

## How configured

Ruff check/format and standard file checks run at the pre-commit stage. A local `commit-msg` hook calls the shared policy script; mypy is kept in CI and the documented local sequence.

## Introduced in stage

S1

## Gotchas

Install both hook types with `uv run pre-commit install --hook-type pre-commit --hook-type commit-msg`.
