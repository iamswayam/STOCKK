# Saved results
Status: Active · Since: v0.4.0 · Last changed: v0.5.0

## What it does
STOCKK saves recent results so repeat requests can return them quickly.
If a source is temporarily unavailable, older saved information can still be shown.

## Why it matters
You can keep working through brief interruptions without hiding that information may be old.

## Limits
Saved results expire after a configured time and remain on the local machine.
Older values are used only for temporary source failures, not when the source reports no data.

## History
| Version | What changed |
|---|---|
| v0.4.0 | Added saved quotes and daily history. |
| v0.5.0 | Added saved company figures and headlines. |

## Related
[Live quotes](./live-quotes.md) · [Company facts](./fundamentals.md) · [Market headlines](./market-news.md)

For engineers: [Market data LLD](../../../../docs/architecture/lld/market-data.md) · [Fundamentals and news LLD](../../../../docs/architecture/lld/fundamentals-and-news.md)
