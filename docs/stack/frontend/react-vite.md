# React and Vite

## Purpose

React renders the dashboard and Vite serves the development app and creates static production files.

## Where used

- `frontend/src/`
- `frontend/vite.config.ts`

## How configured

TypeScript is strict with unchecked indexed access. React Router handles `/` and `/about`. Vite
proxies `/api` and `/health` to the local backend; `VITE_API_PROXY_TARGET` can override localhost.

## Introduced in stage

F1, resolved to current stable versions in `frontend/package-lock.json`.

## Gotchas

No hosting or server-side rendering is part of F1. The browser uses only relative API URLs and
locally served assets.
