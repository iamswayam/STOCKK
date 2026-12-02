# Friendly errors
Status: Active · Since: v0.2.0 · Last changed: v0.2.0

## What it does
When a request fails, STOCKK returns a consistent explanation and request reference.
Private details from an outside service are not included.

## Why it matters
You can understand what went wrong without exposing internal information.

## Try it
**PowerShell**
```powershell
Invoke-RestMethod "http://127.0.0.1:8000/api/v1/instruments/NSE/%20/quote"
```
**curl**
```shell
curl "http://127.0.0.1:8000/api/v1/instruments/NSE/%20/quote"
```

## Limits
Some outside-service failures can be described only as temporarily unavailable.

## History
| Version | What changed |
|---|---|
| v0.2.0 | Added consistent, privacy-safe error responses. |

## Related
[Request tracking](./request-tracking.md) · [Health and readiness](./health-and-readiness.md)

For engineers: [Core and API foundations](../../../../docs/architecture/lld/core-and-api-foundations.md)
