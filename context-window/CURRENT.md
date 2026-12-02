# Current Project Snapshot

## Project one-liner
Evidence-driven research intelligence for Indian equity markets.

## Current stage and status
S5 is implemented on `feat/s5-fundamentals-news`; local verification passed and the branch is being
prepared for PR review. S4 is merged as PR #4.

## Architecture in 5 lines
- Domain is immutable, framework-independent Python and imports no third-party packages.
- Application owns use cases and provider ports; values carry source and retrieval provenance.
- Infrastructure adapts external data, throttles Yahoo requests, and owns the SQLite cache.
- Interfaces expose read-only prices, fundamentals, headlines, health, and readiness.
- Bootstrap composes adapters; evidence flows from providers through use cases to API responses.

## What exists
- Domain models for instruments, quotes, history, fundamentals, news, evidence, findings, and reports.
- `Evidence.subject` is optional only for NEWS; `None` represents market-wide news and IDs use `MARKET`.
- Read-only quote, history, fundamentals, company-news, and market-wide news routes.
- Yahoo fundamentals and RSS/Atom headline providers; the news feed list is empty by default.
- Shared cache-aside and stale-if-error behavior; quote, history, fundamentals, and news cache kinds.
- One shared Yahoo throttle for quotes, history, and fundamentals.
- Offline provider/API tests, synthetic RSS fixtures, architecture checks, and CI quality gates.
- Product changelog backfilled through v0.5.0.

## What does not exist yet
- Approved default news feeds, LLM integrations, agents, report workflows, or durable persistence.
- Investment advice, broker integration, or order execution.

## Key decisions
- Yahoo provides no reliable fundamentals as-of date; `as_of` is the injected retrieval time.
- Ratios use fractions; Yahoo debt-to-equity percentage points are divided by 100.
- NEWS may be market-wide; other evidence kinds require an instrument subject.
- News returns title/link metadata only; feeds require verified permission for automated access.
- The package version remains unchanged until v1.0.0.

## Next step
Finish the PR review and CI gate for S5; after merge, begin S6 from the checklist.

## Pointers
- [Stage checklist](../docs/checklist/v1-checklist.md)
- [Feature catalogue](../changelog/features/README.md)
- [S5 fundamentals and news LLD](../docs/architecture/lld/fundamentals-and-news.md)
- [Domain model LLD](../docs/architecture/lld/domain-model.md)
- [Optional evidence subject ADR](../docs/architecture/adr/0009-optional-evidence-subject.md)
- [Fundamentals and news strategy ADR](../docs/architecture/adr/0010-fundamentals-and-news-strategy.md)
- [Product changelog ADR](../docs/architecture/adr/0011-product-changelog.md)
- [Technology stack](../docs/stack/README.md)
