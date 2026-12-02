# Free-Tier Provider Registry

This registry tracks candidates only; every entry is planned and not yet integrated as a provider.
Free-tier limits and terms can change without notice; verify them in the provider console before use.
Where a provider console does not apply, verify the host or publisher's current terms and limits.

| Provider | Purpose | Key needed | Limits (verify in provider console, changes without notice) | Terms and data-use caveats | Planned stage | Status |
|---|---|---|---|---|---|---|
| Groq | LLM inference | Yes | Check console; verify in provider console, changes without notice | Review model license, retention, and acceptable-use terms; do not send secrets | S6 | planned, not yet integrated |
| Gemini | LLM inference | Yes | Check console; verify in provider console, changes without notice | Review model license, retention, and acceptable-use terms; do not send secrets | S6 | planned, not yet integrated |
| OpenRouter (free models) | LLM inference | Yes | Check console; availability changes without notice | Review each model's license, routing, retention, and acceptable-use terms | S6 | planned, not yet integrated |
| Cerebras | LLM inference | Yes | Check console; verify in provider console, changes without notice | Review model license, retention, and acceptable-use terms; do not send secrets | S6 | planned, not yet integrated |
| yfinance | Market data | No key planned | Check current source and host limits; changes without notice | Unofficial access; verify Yahoo Finance terms and redistribution constraints | S4 | planned, not yet integrated |
| Public RSS feeds | News | Depends on publisher | Check each feed; changes without notice | Follow publisher copyright, licensing, and feed terms | S5 | planned, not yet integrated |
| SQLite | Local persistence | No | Check host disk limits; changes without notice | Apply local access control, retention, and backup policies | S9 | planned, not yet integrated |
| GitHub Actions | CI | No provider key planned | Check console; verify in provider console, changes without notice | Review workflow permissions and current hosted-runner terms | S1 | planned, not yet integrated |

The existing S1 GitHub Actions workflow is a CI quality gate; this registry entry tracks any future use as a provider service and remains unapproved for integration.
