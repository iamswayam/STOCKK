# Ruff

## Purpose

Ruff checks Python style and imports, and formats Python files.

## Where used

- `backend/pyproject.toml`
- `scripts/hooks/check_commit_message.py`
- `.pre-commit-config.yaml`
- `.github/workflows/ci.yml`

## How configured

The backend config sets a 100-character line length and the E, F, I, B, UP, SIM, N, C4, PT, and RUF rules. CI also checks the repository hook script. Pre-commit runs fix and format hooks; CI checks without modifying files.

## Introduced in stage

S1

## Gotchas

Keep the pre-commit and CI Ruff hook versions aligned with the backend dependency constraint.
