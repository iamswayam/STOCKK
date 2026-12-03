# Live quotes
Status: Active · Since: v0.4.0 · Last changed: v0.4.0

## What it does
You can request a recent price, the previous close, and trading volume for an NSE or BSE instrument.
Prices are returned as exact decimal strings.

## Why it matters
You can see a concise view of the latest available market information.

## Try it
**PowerShell**
```powershell
Invoke-RestMethod "http://127.0.0.1:8000/api/v1/instruments/NSE/RELIANCE/quote"
```
**curl**
```shell
curl "http://127.0.0.1:8000/api/v1/instruments/NSE/RELIANCE/quote"
```

## Limits
Yahoo Finance is an unofficial free public source; prices may be delayed, missing, or unavailable.

## History
| Version | What changed |
|---|---|
| v0.4.0 | Added read-only quotes for NSE and BSE instruments. |

## Related
[Price history](./price-history.md) · [Source protection](./rate-limit-protection.md)

For engineers: [Market data LLD](../../../../docs/architecture/lld/market-data.md)
