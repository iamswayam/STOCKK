# Engineering Workflow

## Branches and commits

Use one branch per stage, named `feat/sN-<slug>`. Use Conventional Commit subjects, for example `feat: add evidence domain model` or `test: cover quote validation`. Keep pull requests small and limited to the active checklist stage; merge with squash. S0 is the one authorized direct-to-main exception.

## Pull requests

Use the repository pull request template. State the stage, scope, checklist items, context log, tests, and documentation updates. Include exact validation commands and results; report checks that were not run. Do not claim unsupported behavior or evidence.

## Definition of done

Only these stage records are required:

1. Tick the relevant checklist items.
2. Add one stage log of at most 30 lines and rewrite `context-window/CURRENT.md` to at most 40 lines.
3. Add one plain-English changelog block of at most 10 lines.
4. Add an ADR only when a real decision was made; keep it to at most 40 lines.
5. Update an area README only if its run instructions changed.

Do not add per-folder READMEs for new subfolders, per-feature changelog pages, or per-technology
stack pages; use the existing stack table. Keep tests focused on the required behavior and do not
chase coverage percentages. Run frontend lint, typecheck, tests, and build once at the stage gate.

Authorship: the repository owner is the sole author; no AI co-author or attribution trailers, ever.

Before v1.0.0, the minor number advances by one for each product release (the F1 release is v0.6.0); small changes between releases increment the patch number. Release headlines name their stage. The Python package version remains unchanged until v1.0.0.

## Planned CI gates

CI runs Ruff, strict mypy, pytest with coverage, import-linter, and the pull-request commit policy. Require the aggregate `ci-gate` status check for pull requests.

## Local pre-pull-request sequence

Run this exact sequence from the repository root in PowerShell or bash:

```shell
cd backend
uv sync
uv run ruff check .
uv run ruff check ../scripts
uv run ruff format --check .
uv run ruff format --check ../scripts
uv run mypy src tests
uv run mypy ../scripts/hooks/check_commit_message.py
uv run lint-imports
uv run pytest --cov
```

Install both local hooks once from `backend/`:

```shell
uv run pre-commit install --hook-type pre-commit --hook-type commit-msg
```

## GitHub branch protection

Configure manually in GitHub after CI is available:

- Require pull requests before merging.
- Require the single `ci-gate` status check.
- Require branches to be up to date before merging.
- Require conversation resolution.
- Allow squash merging and disable direct pushes to `main`.
