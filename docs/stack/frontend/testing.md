# Frontend Testing

## Purpose

Vitest, React Testing Library, user-event, MSW, and axe checks cover frontend behavior offline.

## Where used

- `frontend/tests/`
- Component and shared-library tests

## How configured

Vitest uses jsdom and MSW; API requests are intercepted with typed fixtures. The coverage gate
requires at least 85% statement, branch, function, and line coverage for app source, excluding
generated API declarations and the bootstrap entry.

## Introduced in stage

F1, versions recorded in `frontend/package-lock.json`.

## Gotchas

Tests must never access the public internet or depend on a real quote/news response.
