# ADR 0014 — Local terminal interface

## Status
Accepted.

## Context
L2 adds a small local interface without a router or component toolkit.

## Decision
Add `frontend/` using Preact, strict TypeScript, one plain CSS file, and one Source Sans 3 variable font.

## Consequences
Vite proxies API and SSE requests to the local backend; the frontend stays read-only and local.
