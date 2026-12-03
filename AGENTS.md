# STOCKK Agent Instructions

These are the canonical rules for every AI coder working in this repository.

## Read order

Read `AGENTS.md`, then `context-window/CURRENT.md`, then `docs/checklist/v1-checklist.md`, then the relevant low-level design (LLD) in `docs/architecture/lld/`. For frontend work, also read `changelog/features/README.md`, the relevant frontend LLD, and the latest stage log in `context-window/log/`.

## Workflow

1. Never commit directly to `main`. Use one branch per stage, named `feat/sN-<slug>`.
2. Use Conventional Commits, small pull requests, and squash merges.
3. Work only within the current stage's scope. Do not invent features. Ask in the pull request description when requirements are ambiguous.
4. Do not add a top-level folder without an architecture decision record (ADR). Prefer subfolders over many files in one folder.
5. Definition of done for each stage:
   - Tick the relevant checklist items.
   - Add one stage log of at most 30 lines and rewrite `context-window/CURRENT.md` to at most 40 lines.
   - Add one plain-English changelog block of at most 10 lines.
   - Add an ADR only for a real decision; keep it to at most 40 lines.
   - Update an area README only when its run instructions change.
   - Keep tests focused on required behavior; do not chase coverage percentages.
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
- In the frontend, shared modules import neither app nor feature code; features import other features only through their public `index.ts`. Do not add a UI/runtime dependency without owner approval. Do not make external runtime requests; assets and fonts are self-hosted.
- Do not add per-folder READMEs for new subfolders, feature changelog pages, or per-technology stack pages. Use one row in the existing stack table.

## Quality

Everything must be typed, tested, and linted. Frontend changes run lint, typecheck, tests, and build once at the stage gate. Do not claim a check passed unless it was run; include evidence in the pull request.
