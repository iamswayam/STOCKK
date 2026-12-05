# ADR 0017 — GDELT headlines index
## Status
Accepted.
## Context
STOCKK needs a terms-approved source for company and market headlines without copying article text.
## Decision
- Use the GDELT Project DOC 2.0 API; its terms allow unrestricted use and redistribution, with project citation and link.
- Request English-language sources from India for the previous three days; return titles, links, domains, and UTC seen dates only.
- Credit and link the GDELT Project in the headlines rail; retain the 15-minute cache and stale-if-error behavior.
- Reject Google News RSS and publisher feeds because automated-use terms were not acceptable.
- Defer Tavily as an optional agent tool until a chat agent exists, with a maximum budget of 20 credits per day.
## Consequences
Headlines are indexed links, not verified reporting or article content. GDELT rate limits may produce stale results or an unavailable response.
Company queries prefer an Instrument or scrip-master name with its ticker; otherwise they use the symbol alone.
