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

## Planned CI gates

S1 will establish linting, strict type checking, tests, and architecture import contracts in GitHub Actions. The intended gates are Ruff, mypy strict, pytest, and import-linter; this workflow is planned, not present in S0.

## GitHub branch protection

Configure manually in GitHub after CI is available:

- Require pull requests before merging.
- Require the CI status checks for lint, types, tests, and architecture contracts.
- Require branches to be up to date before merging.
- Require conversation resolution.
- Allow squash merging and disable direct pushes to `main`.
