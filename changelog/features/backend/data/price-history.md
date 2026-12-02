# Price history
Status: Active · Since: v0.4.0 · Last changed: v0.4.0

## What it does
You can request daily prices for a chosen date range.
The end date is included, and each day shows open, high, low, close, and volume.

## Why it matters
You can review how a company's market price changed over time.

## Try it
**PowerShell**
```powershell
Invoke-RestMethod "http://127.0.0.1:8000/api/v1/instruments/NSE/RELIANCE/history?start=2026-01-01&end=2026-01-31"
```
**curl**
```shell
curl "http://127.0.0.1:8000/api/v1/instruments/NSE/RELIANCE/history?start=2026-01-01&end=2026-01-31"
```

## Limits
Requests cover at most five years. Days without usable source data may be absent.

## History
| Version | What changed |
|---|---|
| v0.4.0 | Added daily history with inclusive date bounds. |

## Related
[Live quotes](./live-quotes.md) · [Saved results](./smart-caching.md)

For engineers: [Market data LLD](../../../../docs/architecture/lld/market-data.md)
