# Agent roadmap

## Built

- A bounded, read-only research agent with five instrument-bound tools, evidence validation, one repair attempt, and a degraded fallback.
- A session Ask panel with cited evidence, cancellation, visible usage, and an in-memory history per stock.
- A headline rail that continues to use the GDELT Project index.

## Planned, in order

1. **Supervisor with technical, fundamental, and news analysts** — separate specialist work may make complex questions easier to check. **Size: M. Owner decision:** define when to delegate rather than use the current tools directly.
2. **Budgeted web-search tool (Tavily)** — fill research gaps that company data and headlines cannot answer. **Size: M. Owner decision:** approve any signup first; cap usage at 20 credits per day.
3. **Run journal** — keep a local record of each question, tools, evidence, and token usage for later review. **Size: M. Owner decision:** set retention and deletion behavior.
4. **Small evaluation set** — measure whether known facts receive correct citations before changing prompts or models. **Size: S. Owner decision:** approve the initial questions and expected facts.
5. **Versioned prompt files** — make prompt changes reviewable and tie results to a prompt version. **Size: S. Owner decision:** choose the versioning and migration convention.
6. **Streaming answers** — show progress as the agent works instead of waiting for the complete response. **Size: M. Owner decision:** decide which intermediate details are safe to display.
7. **Saved research and a read-only portfolio view** — revisit answers and compare research across user-selected holdings without broker actions. **Size: L. Owner decision:** define local persistence and portfolio-data boundaries.
8. **Intraday data tools** — answer questions about shorter time windows when an approved data source supports them. **Size: L. Owner decision:** approve the source and its terms before implementation.
9. **Guardrails and refusal tests** — verify that unsupported, advice-seeking, and unsafe questions are handled consistently. **Size: M. Owner decision:** approve the refusal policy and evaluation cases.
