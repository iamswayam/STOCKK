# Current Project Snapshot

## Status
- A2 is merged; current product version is v0.12.0.
- Broker integration is optional and disabled by default.
- Never start the backend for model-feature testing; never make real model calls.
- SPEED-1 backend suite: 225.86s before, 113.69s after; the under-90s target was missed.

## Architecture
- Domain -> application -> agents / infrastructure / interfaces; bootstrap composes dependencies.
- ResearchAgent uses LangGraph and the application-owned LanguageModel port.
- Market history is daily OHLCV; GDELT supplies cached headline-only news.
- Agent routes: `POST /api/v1/agent/ask`, `GET /api/v1/agent/usage`.
- Agent limits: 4 model calls, 6 distinct tools, 45 seconds, ~6,000 estimated input tokens.
- No order, trading, buy/sell/hold, or target-price capability.

## Documentation
- Root `CHANGELOG.md`; consolidated [technology stack](../docs/stack.md).
- [Architecture decisions](../docs/architecture/adr/README.md); [agent overview](../docs/agents/overview.md).
- `context-window/CURRENT.md` is the sole current working snapshot; no stage-log archive.

## Shipping
- When done, run `git push -u origin <branch>`, then stop.
- Do not run `gh pr create/list/view/checks`, `gh run watch`, `gh api`, or any PR tool; do not open, poll, retry, or validate a PR or CI.
- Final report includes `https://github.com/iamswayam/STOCKK/pull/new/<branch>` and a PR summary of at most 8 lines; the owner opens the PR.

## Open items
- CLEAN-2: documentation accuracy pass.
- README refresh.
