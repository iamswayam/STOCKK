# S5 — Fundamentals and news

**Title:** Fundamentals and news adapters plus product changelog
**Timestamp (IST):** 2026-12-03 05:17 IST
**Branch:** `feat/s5-fundamentals-news`
**Stage:** S5
**Author (tool/model):** Repository owner

## What was implemented

- Made `Evidence.subject` optional only for NEWS. The canonical subject token is `MARKET` when
  subject is absent; existing instrument evidence IDs remain unchanged. `from_news_item` derives
  its subject from the item, and reports accept market-wide NEWS for any report instrument.
- Added fundamentals and news application ports and use cases, cached providers, and read-only API
  routes for instrument fundamentals, instrument news, and market-wide news.
- Added Yahoo fundamentals through the existing gateway and a single throttle shared by quote,
  history, and fundamentals requests.
- Extracted reusable cache-aside/stale-if-error behavior and added SQLite serialization for
  fundamentals and headline-only news.
- Added an HTTPX RSS/Atom provider with bounded responses, timeouts, redirects, configured URLs,
  safe XML parsing, whole-word headline filtering, URL deduplication, and partial-feed failure
  handling.
- Added S5 architecture and technology notes and the plain-English product changelog for v0.0.1
  through v0.5.0.

## Files added/changed (grouped)

- Domain: evidence model/factory, research report validation, focused tests, ADR 0009, and the
  domain-model LLD.
- Application: fundamentals/news ports and use cases, plus fake-provider tests.
- Infrastructure and bootstrap: Yahoo fundamentals, shared throttle, generic cache helper,
  cache serialization, RSS provider, settings, and provider wiring.
- API and tests: schemas, routes, integration tests, synthetic RSS fixtures, and one marked-live
  smoke test.
- Documentation and policy: ADRs 0010/0011, fundamentals/news LLD, stack/provider pages, backend
  instructions, root README, checklist, AGENTS, PR template, and engineering workflow.
- Changelog: release log, catalogue, 19 feature pages, and folder READMEs.
- Context: this stage log and the rewritten current snapshot.

## Decisions and why

- Existing instrument evidence IDs are kept byte-for-byte stable; `MARKET` makes market-wide NEWS
  IDs deterministic without inventing an instrument.
- The installed yfinance version was 1.8.0. The single live RELIANCE.NS sample returned
  `dividendYield=0.44`, `returnOnEquity=0.08759`, and `debtToEquity=44.325`; the first two are
  retained as fractions and debt-to-equity is normalized to `0.44325`. Yahoo supplies no reliable
  fundamentals as-of date, so `as_of` is the injected retrieval clock and `period_end=None`.
- Cache kinds are `quote`, `history`, `fundamentals`, and `news`; stale values are used only for
  provider-unavailable/rate-limit failures, not `NotFoundError`.
- No feed was enabled by default because automated-use permission was not confirmed. Feed URLs
  remain settings-only; the HTTP API cannot choose a feed.
- The changelog version follows the stage number before v1.0.0. `pyproject.toml` is intentionally
  not bumped before the first complete v1 release.

## Dependency versions

- `httpx==0.29.0`
- `defusedxml==0.7.1`
- `yfinance==1.8.0`

`uv sync` resolved and checked 69 locked packages.

## Feed verification

Each candidate was fetched once on 2026-12-03 and returned valid RSS: Mint markets (35 entries),
Moneycontrol latest news (15), The Hindu markets (60), Economic Times markets (50), and a Google
News RELIANCE search (25). Only HTTP status, XML root, count, and response size were recorded.

- Mint terms prohibit automated crawlers/scrapers: excluded.
- Moneycontrol terms page returned 503: permission unverified; excluded.
- The Hindu and Economic Times terms pages returned 404: permission unverified; excluded.
- Google Terms defer to machine-readable restrictions and its RSS path is disallowed by
  `robots.txt`: excluded.

The default list is empty. The live RSS smoke test therefore skipped; no article body was read,
stored, or returned.

## Import contract proof

Temporarily added `import httpx` to `stockk.application.ports.news` and ran
`uv run lint-imports`. It failed as expected: the framework-independence contract and the
HTTP/XML-infrastructure-only contract both identified the violation (9 kept, 2 broken). Removed
the temporary import and reran the command: all 11 contracts passed.

## Verification

- `uv sync` — passed; 69 packages checked.
- `uv run ruff check .` and `uv run ruff check ../scripts` — passed.
- `uv run ruff format --check .` and `uv run ruff format --check ../scripts` — passed.
- `uv run mypy src tests` and `uv run mypy ../scripts/hooks/check_commit_message.py` — passed.
- `uv run lint-imports` — 11 contracts passed.
- `uv run pytest --cov` — 243 passed, 3 live tests deselected; total coverage 96.02%.
- `uv run pytest tests/live/test_fundamentals_news_smoke.py -q -m live -s` — Yahoo RELIANCE
  fundamentals passed once; configured RSS smoke skipped because the approved feed list is empty.
- `uv run --project backend pre-commit run --files $files` from the repository root, with `$files`
  set to changed and untracked paths — passed Ruff, format, end-of-file, whitespace, and TOML hooks.
- `uv run --project backend python scripts/hooks/check_commit_message.py --range origin/main..HEAD`
  — passed the branch commit-message and authorship policy.
- `gh run watch 46999116185 --exit-status` — PR #5 CI passed: lint, architecture, commit-policy,
  tests, types, and the aggregate gate. GitHub emitted Node.js 20 deprecation warnings for
  `actions/checkout@v4` and `astral-sh/setup-uv@v6`; no job failed.
- Markdown audit — 128 repository Markdown files checked; all internal links resolve and fences
  and whitespace are clean. All 19 feature pages are indexed and at most 40 lines; all release
  bullets link to feature pages.

## Deviations from plan

- No default news feeds were shipped: every candidate's content endpoint worked, but none had
  verified terms allowing automated retrieval. The optional Google News feed was excluded because
  its RSS path is disallowed by its robots rules.
- The live RSS smoke test could not exercise the adapter against a default feed and skipped as
  designed. The five candidate endpoints were fetched manually once for verification.

## Open questions

- Configure a default RSS feed only after the publisher's current terms explicitly permit automated
  retrieval.
- PR #5 is open and its CI is green; maintainer review and merge remain.

## Next stage start here

After S5 is merged, read `AGENTS.md`, `context-window/CURRENT.md`,
`docs/checklist/v1-checklist.md`, and the relevant S6 design documents. Use
`changelog/features/README.md` to avoid documenting an existing feature as new.
