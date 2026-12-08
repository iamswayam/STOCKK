# Agentic research in STOCKK

## What an agent is

An agent is a program that uses a language model to choose a bounded next step. In STOCKK, it receives one stock and one question. It can ask read-only tools for a quote, price history, technicals, fundamentals, or headlines. It then writes a short answer grounded in the evidence those tools return. If the answer cannot be checked, STOCKK returns the gathered evidence without unsupported findings.

## The one-page picture

```mermaid
flowchart TD
  Q["Question + one instrument"] --> D["Decide"]
  D -->|one tool or 1–3 tools| R["Run selected tools"]
  R -->|evidence IDs + summaries| D
  D -->|final or budget stop| V{"Verify citations"}
  V -->|valid| A["Cited answer"]
  V -->|invalid; one repair left| P["Repair with exact error"]
  P --> V
  V -->|still invalid| X["Degraded: evidence, no findings"]
  D -.-> B["Budgets: 4 model calls · 6 distinct tools · 45 seconds"]
```

## What LangGraph does here

LangGraph connects four small steps: decide, run a tool, verify, and repair. It carries the run state and routes the next step; it does not fetch market data, decide whether a citation is true, or call a provider by itself. STOCKK owns the small model adapters and the `LanguageModel` port; it does not use LangChain's model integrations.

## How one question flows

1. The API validates the exchange, symbol, and question, then binds the run to that one instrument.
2. The agent checks its in-memory answer cache and takes the single-run lock. A run is bounded by its timeout and call budgets.
3. The model chooses one tool or one set of up to three distinct tools. A set runs concurrently; each new tool counts toward the tool budget.
4. Each tool returns compact data with evidence IDs and the matching evidence summaries. The model is told that tool output is untrusted data.
5. The model drafts a final answer. STOCKK checks that it has a finding and that every cited ID exists in this run's evidence book.
6. If verification fails, the model gets one repair call with the exact error. If that still fails or a budget is exhausted, STOCKK returns evidence and no findings.

### RELIANCE test example, 7 December 2026

The scripted offline example selects technicals, then selects fundamentals and news, drafts a final answer with an invalid citation, and makes one repair using a collected headline ID. That is four model calls: two tool choices, one draft, and one repair. It is a test scenario, not a live provider run.

## Tools and evidence

| Tool | What it returns | Evidence it creates |
|---|---|---|
| `quote` | Latest quote, change, and volume | Quote fact |
| `price_summary` | Return, high, low, and average volume over 30 and 90 trading days | One fact per calculated metric |
| `technicals` | Last close, moving averages, RSI, MACD, Bollinger %B, ATR, and 52-week range | Decimal-computed comparison and signal summaries |
| `fundamentals` | Available company metrics and the fields that are missing | One value-bearing fact per available metric group |
| `news` | Up to five recent headline titles and publishers | One headline fact per item |

## The evidence rule: cited or rejected

Every answer finding must cite evidence collected by the current run. Unknown IDs, empty findings, or failed verification are rejected; one repair is allowed, then the result is degraded with no findings. The code writes numeric comparisons into evidence summaries using `Decimal`, so the model quotes checked comparisons instead of inventing or recalculating them.

## Budgets and model limits

- Per question: at most 4 model calls, 6 distinct tools, 45 seconds, and about 6,000 estimated input tokens.
- Gemini `gemini-3.5-flash-lite`: 15 requests per minute and 500 per day; STOCKK stops selecting a provider near 90% of its configured daily limit.
- Groq `openai/gpt-oss-120b`: 30 requests per minute, 1,000 per day, 8,000 tokens per minute; the same daily soft-cap rule applies.
- A provider that rate-limits is cooled down for its retry interval; a temporary server failure or timeout cools it down for 60 seconds.

## Safety rules

The agent is read-only and has no order or trading tools. It does not give buy, sell, or hold advice or price targets. Logs contain operational counts and provider metadata, never prompts, answers, or keys. Tests block outbound requests to real model hosts and use scripted fake models; do not start the backend to test model features.

## Where the code lives

- [Research graph](../../backend/src/stockk/agents/research_agent.py) — decisions, budgets, verification, and repair.
- [Research tools](../../backend/src/stockk/agents/tools.py) and [system prompt](../../backend/src/stockk/agents/prompts.py).
- [Language-model port](../../backend/src/stockk/application/ports/language_model.py) and [REST adapters](../../backend/src/stockk/infrastructure/llm/).
- [Agent API routes](../../backend/src/stockk/interfaces/api/routers/agent.py) and bootstrap wiring in `backend/src/stockk/bootstrap/`.
- [Ask panel](../../frontend/src/AgentPanel.tsx) and [answer parsing and API helpers](../../frontend/src/agent.ts).
- [Offline agent tests](../../backend/tests/unit/test_agent.py) and [frontend pure-function tests](../../frontend/tests/format.test.mjs).

## Glossary

- **Node:** one step in the graph, such as deciding or verifying.
- **Edge:** a rule that chooses which node runs next.
- **State:** the question, tool results, evidence, and counters carried through a run.
- **Tool:** a deterministic, read-only function that retrieves or computes research data.
- **Evidence:** a source-tagged record that can support a finding.
- **Budget:** a hard limit on calls, tools, time, or input size.
- **Fallback:** trying the next configured model provider after a provider fails or is skipped.
- **Degraded:** a safe response with gathered evidence but no unverified findings.
