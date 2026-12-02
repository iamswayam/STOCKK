# Engineering Workflow

## Branches and commits

Use one branch per stage, named `feat/sN-<slug>`. Use Conventional Commit subjects, for example `feat: add evidence domain model` or `test: cover quote validation`. Keep pull requests small and limited to the active checklist stage; merge with squash. S0 is the one authorized direct-to-main exception.

## Pull requests

Use the repository pull request template. State the stage, scope, checklist items, context log, tests, and documentation updates. Include exact validation commands and results; report checks that were not run. Do not claim unsupported behavior or evidence.

## Definition of done

Before completing a stage:

1. Tick and annotate its checklist items.
2. Append a stage log in `context-window/log/`.
3. Rewrite `context-window/CURRENT.md`.
4. Update the `README.md` for each folder touched.
5. Add or update a stack page for every newly introduced technology.
6. Add or update an LLD for each module built.

Authorship: the repository owner is the sole author; no AI co-author or attribution trailers, ever.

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
