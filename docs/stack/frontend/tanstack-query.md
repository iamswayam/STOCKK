# TanStack Query

## Purpose

TanStack Query manages API request state and short-lived browser cache state.

## Where used

- `frontend/src/app/providers.tsx`
- Feature query hooks under `frontend/src/features/`

## How configured

Quotes use a 60-second stale time, 10-minute garbage-collection time, no polling, and no focus or
reconnect refetch. Errors retry once only for server or network failures. Watchlist quote loads
share a concurrency limit of two; refresh is user initiated with a 15-second cooldown.

## Introduced in stage

F1, version recorded in `frontend/package-lock.json`.

## Gotchas

The browser cache is transient and does not replace the backend's provider/cache rules.
