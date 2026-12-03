# Source protection
Status: Active · Since: v0.4.0 · Last changed: v0.5.0

## What it does
STOCKK spaces requests to Yahoo Finance and pauses after the source asks it to slow down.
The same safety limit now covers prices, history, and company figures.

## Why it matters
It helps avoid overwhelming a free public source and reduces unnecessary failures.

## Limits
This protection cannot prevent a source from changing its rules or blocking access.

## History
| Version | What changed |
|---|---|
| v0.4.0 | Added spacing and pause behavior for market prices and history. |
| v0.5.0 | Shared the same protection across all Yahoo requests. |

## Related
[Live quotes](./live-quotes.md) · [Company facts](./fundamentals.md)

For engineers: [Market data LLD](../../../../docs/architecture/lld/market-data.md) · [Fundamentals and news LLD](../../../../docs/architecture/lld/fundamentals-and-news.md)
