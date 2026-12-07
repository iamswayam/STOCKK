# 0018 — Bounded research agent and language models

Status: Accepted · 2026-12-06

## Decision

- Use LangGraph for one bounded research workflow and an application-owned model port.
- Gemini `gemini-3.5-flash-lite` is primary; Groq `openai/gpt-oss-120b` is fallback.
- Call both provider REST APIs with existing httpx; do not add provider SDKs.
- Keep tools deterministic and bound to the requested instrument; models cannot select symbols.
- Permit at most 4 model calls, 6 distinct tool calls, 45 seconds, and about 6,000 estimated input tokens.
- Track requests and tokens per provider in SQLite using the Asia/Kolkata day boundary.
- Verify every finding against evidence collected by the run; allow one repair, then return a degraded response without findings.
- Write numeric comparisons in Decimal code; the model quotes evidence summaries instead of computing comparisons.
- Group available fundamentals into value-bearing evidence lines and send each evidence ID with its summary to the model.
- Let one decision request up to three distinct tools concurrently; count each tool against the per-run budget.
- Cool down a provider for 60 seconds after HTTP 5xx or timeout before trying it again.
- Never expose order or trading tools, investment advice, or price targets.
- Defer Tavily to an optional agent tool when chat exists, budgeted at no more than 20 credits per day.
- Exclude Gemini 3.8 Flash: its free tier permits only 20 requests per day.
- Reject RSS and Google News as defaults due to their terms; use GDELT DOC 2.0 for headlines.

## Consequences

- Provider failures or quota exhaustion do not fabricate findings; usage remains auditable.
- A model key is optional for the rest of the application, and the agent reports missing key names.
