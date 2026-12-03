# STOCKK Agent Instructions

These are the canonical rules for every AI coder working in this repository.

## Read order

Read `AGENTS.md`, then `context-window/CURRENT.md`, then `docs/checklist/v1-checklist.md`, then the relevant low-level design (LLD) in `docs/architecture/lld/`. Read `changelog/features/README.md` when you need to know what already exists.

## Workflow

1. Never commit directly to `main`. Use one branch per stage, named `feat/sN-<slug>`.
2. Use Conventional Commits, small pull requests, and squash merges.
3. Work only within the current stage's scope. Do not invent features. Ask in the pull request description when requirements are ambiguous.
4. Do not add a top-level folder without an architecture decision record (ADR). Prefer subfolders over many files in one folder.
5. Before finishing any stage:
   - Tick and annotate `docs/checklist/v1-checklist.md`.
   - Append a stage log in `context-window/log/`.
   - Rewrite `context-window/CURRENT.md`.
   - Update the `README.md` in every folder touched.
   - Create or update a technology page under the appropriate `docs/stack/` subfolder for each technology introduced.
   - Add or update the LLD for each module built.
   - (g) Update the changelog: add the new version block at the top of `changelog/CHANGELOG.md`, create or update every affected feature page and its History table, update `changelog/features/README.md`, and update the version shown in the root `README.md`.
6. Every claim made by an agent must cite an evidence reference.
7. Authorship: the repository owner is the sole author; no AI co-author or attribution trailers, ever.
8. Zero-cost: never introduce a paid API, paid database, paid hosting or paid SaaS. Every external provider sits behind a port in application/ports so it can be swapped. Free-tier keys come from environment variables only and are never committed. Tests never call real external services.

## Architecture boundaries

Dependencies point inward: `domain <- application <- agents/infrastructure/interfaces`; the bootstrap is the composition root and wires the system together.

- `domain` and `application` must never import FastAPI, LangChain, or LangGraph.
- LangGraph belongs only in `agents/`.
- LangChain belongs only in `infrastructure/`.
- Do not import across these forbidden boundaries.
- Keep core domain and application modules framework-agnostic.

## Quality

Everything must be typed, tested, and linted. Do not claim a check passed unless it was run; include evidence in the pull request.
