# ADR 0012: Lean working rules

## Status
Accepted

## Context
The previous process made small changes slow: warnings-as-errors and coverage gates failed on
non-critical conditions, while per-folder documentation and repeated broad checks added effort
without improving the core read-only research behavior.

## Decision
Use sequential commands, focused checks during work, and one full suite at the end. Stop a command
after three minutes without output and allow no more than two fix attempts per failure. Remove
pytest warning escalation and coverage thresholds while keeping pytest-cov installed. Consolidate
backend CI into one sequential job and keep a single `ci-gate`. Keep documentation to checklist,
short current snapshot, concise changelog when product behavior changes, and justified ADRs.

## Consequences
Routine changes use less time and CI output is easier to interpret. CI still runs lint, strict
types, architecture contracts, and tests. Coverage remains available for diagnosis without acting
as a release gate.
