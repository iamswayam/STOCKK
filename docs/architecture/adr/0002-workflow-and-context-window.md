# ADR 0002: Stage Workflow and Context-Window Memory

## Status

Accepted

## Context

The platform is being delivered in explicit stages. Work needs a durable scope boundary and a compact handoff that does not depend on a single conversation.

## Decision

Use one branch per stage, named `feat/sN-<slug>`, with small pull requests, Conventional Commits, and squash merges. Keep `context-window/CURRENT.md` as a compact snapshot overwritten each stage, and append one timestamped stage record to `context-window/log/`. Update the checklist and relevant folder indexes as part of each stage's definition of done. S0 is the explicitly authorized direct-to-main bootstrap exception; subsequent stages use their own branches.

## Consequences

- Stage scope and completion evidence are visible in version control.
- New work can resume from a short snapshot and retain full history in logs.
- Each stage must keep its checklist, log, snapshot, indexes, stack records, and LLDs synchronized.
- S0 does not establish a general exception to branch-per-stage delivery.
