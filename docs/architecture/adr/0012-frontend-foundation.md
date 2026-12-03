# ADR 0012: Frontend foundation

## Status

Accepted

## Context

The read-only API needs a lightweight research dashboard with no paid service or external browser
request.

## Decision

- Add `frontend/` with React, strict TypeScript, Vite, TanStack Query, CSS Modules, CSS custom
  properties, and npm. Do not use Tailwind or a component kit.
- Use Source Serif 4 for the wordmark and large prices; Source Sans 3 for all other interface text.
  Bundle Latin-subset font assets locally; make no Google Fonts request.
- Store Paper and Midnight ink tokens as CSS variables. Persist Light/Dark/System preference in
  local storage and set the initial theme before first paint.
- Use Vite's `/api` and `/health` proxy to the local backend; do not change backend CORS.
- Generate committed TypeScript API types from a deterministic OpenAPI snapshot.
- Use conservative TanStack Query defaults, two concurrent quote requests, no polling, and manual
  refresh with a cooldown to protect free public data sources.
- Proposed for F2, pending owner approval: TradingView lightweight-charts. If approved, include
  its Apache-2.0 attribution notice and a link to tradingview.com.

## Consequences

The browser uses local assets and calls only the local STOCKK API. The frontend is contract-typed
and displays quote failures independently. Charts are not part of F1; use of a chart library
requires owner approval at F2.
