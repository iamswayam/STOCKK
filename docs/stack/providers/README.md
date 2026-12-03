# Free-Tier Provider Registry

This registry tracks candidate and integrated providers. Free-tier limits and terms can change
without notice; verify them in the provider console before use.
Where a provider console does not apply, verify the host or publisher's current terms and limits.

| Provider | Purpose | Key needed | Limits (verify in provider console, changes without notice) | Terms and data-use caveats | Planned stage | Status |
|---|---|---|---|---|---|---|
| Groq | LLM inference | Yes | Check console; verify in provider console, changes without notice | Review model license, retention, and acceptable-use terms; do not send secrets | S6 | planned, not yet integrated |
| Gemini | LLM inference | Yes | Check console; verify in provider console, changes without notice | Review model license, retention, and acceptable-use terms; do not send secrets | S6 | planned, not yet integrated |
| OpenRouter (free models) | LLM inference | Yes | Check console; availability changes without notice | Review each model's license, routing, retention, and acceptable-use terms | S6 | planned, not yet integrated |
| Cerebras | LLM inference | Yes | Check console; verify in provider console, changes without notice | Review model license, retention, and acceptable-use terms; do not send secrets | S6 | planned, not yet integrated |
| yfinance | Quotes, daily history, and fundamentals | No key planned | Check current source and host limits; changes without notice | Unofficial access; verify Yahoo Finance terms and redistribution constraints; not for investment advice | S4-S5 | integrated behind replaceable ports |
| Configured RSS/Atom feeds | Headline-only news | No key planned | Each feed's terms and availability | Only configure feeds whose terms allow automated retrieval; no unapproved default feeds | S5 | adapter integrated; default list empty |
| SQLite | Local market-data cache; durable persistence later | No | Local disk capacity | S4 cache only; durable persistence is planned for S9 | S4/S9 | cache integrated; persistence planned |
| GitHub Actions | CI | No provider key planned | Check console; verify in provider console, changes without notice | Review workflow permissions and current hosted-runner terms | S1 | planned, not yet integrated |

The existing S1 GitHub Actions workflow is a CI quality gate; this registry entry tracks any future use as a provider service and remains unapproved for integration.

Provider details: [yfinance](./yfinance.md), [news feed verification](./news-feeds.md).
