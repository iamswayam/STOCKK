# pydantic-settings

## Purpose

Loads and validates immutable application settings from environment variables and the local environment file.

## Where used

- `backend/pyproject.toml`
- `backend/src/stockk/core/config.py`
- `backend/src/stockk/bootstrap/app.py`

## How configured

`SettingsConfigDict` uses the `STOCKK_` prefix, reads `backend/.env`, and freezes each instance. `get_settings()` caches the default settings; bootstrap can receive an explicit settings object.

## Introduced in stage

S2.

## Gotchas

Never commit `.env` or provider keys. `python-dotenv` is a transitive dependency used for `.env` loading, not a direct project dependency.
