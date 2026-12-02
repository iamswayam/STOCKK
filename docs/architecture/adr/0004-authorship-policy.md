# ADR 0004: Repository Authorship Policy

## Status

Accepted

## Context

Repository history and contribution metadata must consistently identify the repository owner as the sole author and contributor.

## Decision

Use the existing repository owner Git identity for commits. Do not add AI/tool authorship, co-authorship, sign-off, or generation-attribution trailers to commits, pull requests, code comments, or documentation. Enforce prohibited commit-message terms with a local commit-msg hook and the same script in pull-request CI.

## Consequences

- Commit metadata remains attributable only to the repository owner.
- Local and CI checks reject prohibited attribution terms.
- Commit policy is included in the required `ci-gate`.
