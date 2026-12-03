# Company facts
Status: Active · Since: v0.5.0 · Last changed: v0.5.0

## What it does
You can request selected financial figures such as company value, earnings, and debt.
Unavailable figures appear as missing instead of being guessed.

## Why it matters
You can see which financial details are present before using them in research.

## Try it
**PowerShell**
```powershell
Invoke-RestMethod "http://127.0.0.1:8000/api/v1/instruments/NSE/RELIANCE/fundamentals"
```
**curl**
```shell
curl "http://127.0.0.1:8000/api/v1/instruments/NSE/RELIANCE/fundamentals"
```

## Limits
Yahoo Finance (free public source) may omit or delay figures. The source gives no reliable date for
the snapshot, so STOCKK reports when it retrieved the values.

## History
| Version | What changed |
|---|---|
| v0.5.0 | Added selected financial figures with explicit missing values. |

## Related
[Saved results](./smart-caching.md) · [Source notes](../research/evidence-records.md)

For engineers: [Fundamentals and news LLD](../../../../docs/architecture/lld/fundamentals-and-news.md)
