# ADR 0011: Product changelog

Superseded by ADR 0019.

## Status

Accepted

## Context

Stage logs explain implementation work for engineers, but they do not give non-technical readers a
compact, accurate history of what the product can do. Release notes must not claim planned or
unverified behavior.

## Decision

- Keep a single newest-first product changelog in the root `CHANGELOG.md` with concise feature pages.
- Use `vMAJOR.MINOR.PATCH`; before 1.0, the minor number identifies the stage, and the first complete
  v1 release is `v1.0.0`. A between-stage fix increments the patch number.
- Write in plain English from repository evidence, link every changelog bullet to a feature page,
  and record only shipped behavior with honest limits.
- Backfill S0-S5 once. Every future stage updates the release block, affected feature pages and
  history, feature index, and root README version as part of its definition of done.
- Keep technical implementation paths in each feature page's engineer reference, not the product
  narrative. Do not bump `pyproject.toml` until the v1.0.0 release.

## Consequences

Readers can follow product improvements without relying on commit history or engineering logs.
Authors must verify release facts and keep feature pages and the index synchronized; planned work
stays clearly separate from active capabilities.
