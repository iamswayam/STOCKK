# GitHub Actions

## Purpose

GitHub Actions runs backend quality checks for pull requests and pushes to `main`.

## Where used

- `.github/workflows/ci.yml`
- `.github/dependabot.yml`

## How configured

The workflow uses Python 3.12, uv caching, separate lint/types/architecture/test jobs, and a final `ci-gate`. Pull requests also run the commit-policy job.

## Introduced in stage

S1

## Gotchas

Protect `main` by requiring the single `ci-gate` status check. The commit-policy job runs only for pull requests; the aggregate gate treats it as skipped on pushes to `main`.
