# ADR 0019 — Lean documentation

## Status
Accepted.

## Context
The frozen feature catalogue became stale, and its maintenance cost exceeded its value. Git history retains prior detail.

## Decision
- D1: Move the changelog to the repository root and delete its feature pages and index.
- D2: Delete `context-window/log`; keep the current working snapshot.
- D3: Consolidate stack documentation in `docs/stack.md`.
- D4: Keep READMEs only at the root, selected top-level folders, and core backend layer folders.
- D5: Keep backend and frontend versions aligned.
- These rules supersede ADR 0011 and earlier documentation-per-feature guidance.

## Consequences
Documentation has fewer duplicated indexes to maintain; detailed history remains in Git.
