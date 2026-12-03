# F1 — Frontend foundation

**Timestamp (IST):** 2026-12-03 08:06 IST
**Branch:** `feat/f1-frontend-foundation`
**Stage:** F1
**Author (tool/model):** Repository owner

## What was implemented
- Built a single-page dashboard with dense watchlist rows, search, themes, headlines, and About.
- Reduced the frontend test set to four focused files and consolidated frontend CI into one job.
- Recorded the lean stage-record policy, frontend decision, and v0.6.0 release note.

## Files changed (grouped)
- Frontend: app shell, watchlist table, theme tokens/fonts, tests, and run instructions.
- CI and policy: frontend job, backend coverage threshold, AGENTS, PR template, workflow.
- Docs: checklist, ADR 0012, current snapshot, changelog, and this stage log.

## Decisions and deviations
- Kept the OpenAPI exporter; excluded the canceled contrast script from CI lint.
- Frontend installation stalled, so frontend lint, typecheck, tests, build, and browser checks remain unverified.

## Verification
- Backend Ruff and mypy passed; exporter Ruff and mypy passed.
- `pytest --cov` stopped at 73% progress; no final result.
- Owner later completed `uv run pytest --cov`: 244 passed, 3 deselected, 96.02% coverage.
- `npm ci` did not complete; no frontend checks or build-size measurement.

## Open questions and next step
- Confirm CI installation/build/tests and perform the requested browser/live-data checks.
- Push the branch, open the PR, and watch CI once; do not merge.
