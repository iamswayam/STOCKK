# Current Project Snapshot

## Project
Evidence-driven, read-only research for Indian equity markets.

## Status
S5 backend is merged as PR #5. F1 frontend PR #6 is closed unmerged; the branch remains for reference.
R0 lean working rules are being implemented.

## Architecture
- Domain -> application -> agents, infrastructure, and interfaces.
- Bootstrap composes adapters; outside services sit behind application ports.
- API data includes source and retrieval provenance.
- Backend remains read-only; order placement is out of scope.

## What exists
- Read-only quotes, price history, fundamentals, headlines, health, and readiness.
- Yahoo quote/history data and Yahoo fundamentals; news feeds are disabled by default.
- Existing frontend branch is retained for reference, not the planned UI direction.

## Decisions
- Kotak Neo is the owner-selected live data source; token availability is not confirmed.
- Zerodha Kite was rejected: the free plan has no market data; paid plan is Rs 500/month.
- Yahoo remains fallback for quotes and source for fundamentals only.
- Rebuild the UI lean with Preact, no router or component kit, plain CSS, one Source Sans 3 family,
  tabular figures, and Light/Dark themes; target under 40 KB JavaScript.
- TOTP is typed once per day; broker integration stays read-only and for personal use.

## Next
Finish R0 config and governance, verify backend once, then open a PR without merging.
