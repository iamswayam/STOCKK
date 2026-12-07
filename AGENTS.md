# AGENTS.md - rules for any AI coder in this repo

The owner is the only author. Be fast, minimal and safe.

## Read first
1. context-window/CURRENT.md
2. docs/checklist/v1-checklist.md
3. Only the other files you actually need.

## Git
- Never commit to main. One branch per task. Conventional Commits with plain messages.
- No AI names, "Co-authored-by", or tool credits anywhere (commits, PRs, code, docs).
- Open a PR. Never merge it.

## Boundaries (backend)
- domain -> application -> agents / infrastructure / interfaces. bootstrap wires everything.
- domain and application never import web, broker, LLM or data libraries. `uv run lint-imports` checks this.
- Every outside service sits behind a port in application/ports.

## Money and safety
- Free services only. No paid API, no card, no hosting spend.
- The owner chooses every third-party service, model or provider. Do not pick or sign up for one; propose and wait.
- Secrets live only in .env. Never commit or log them.
- Never start the backend to test model features; the model calls use the owner's real keys.
- Read-only research tool: no order-placement code, ever.
- Broker data is for personal use only. Never expose the app publicly.

## Working fast (most important)
- Run ONE command at a time. Never start parallel or background test runs.
- While working, run only what you changed, for example `uv run pytest -x -q <file>`. Run the full suite ONCE at the end.
- Do not run lint, types, coverage, Markdown checks or CI watchers after every edit; once at the end.
- A failure gets at most 2 fix attempts. Then skip or delete that non-critical test, or revert the change, note it in one line in the PR, and move on. If still blocked, STOP and report. Never loop.
- A command with no output for 3 minutes: stop it and report. Do not retry the same thing.
- Do not refactor working code. Do not add anything not asked for.

## Tests (small on purpose)
- Test only logic that can silently produce wrong money or data: parsing, mapping, formatting, cache expiry, evidence rules.
- About 15 tests per task. No coverage target. Never add tests just to raise a number.

## Docs (small on purpose; write them at the end, max 10 minutes)
- Tick the checklist lines.
- Rewrite context-window/CURRENT.md (max 40 lines).
- Add one block to changelog/CHANGELOG.md (max 10 lines, plain English) when the product changed.
- ADR only when a real decision was made (max 40 lines).
- Update a README only if run instructions changed. No per-folder READMEs. No per-feature pages.
- A per-task log in context-window/log/ is optional (max 15 lines).

## Final report (max 15 lines)
What works, what was cut, what still fails, what the owner must decide.

Frontend: Preact, one CSS file, one font; no new dependency without owner approval.
