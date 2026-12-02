# Health and readiness
Status: Active · Since: v0.0.1 · Last changed: v0.4.0

## What it does
You can check whether the service responds and whether its local storage is working.
The readiness check does not contact market or news sources.

## Why it matters
You can tell a running service from one ready to handle local work.

## Try it
**PowerShell**
```powershell
Invoke-RestMethod "http://127.0.0.1:8000/health"
Invoke-RestMethod "http://127.0.0.1:8000/ready"
```
**curl**
```shell
curl "http://127.0.0.1:8000/health"
curl "http://127.0.0.1:8000/ready"
```

## Limits
These checks do not confirm Yahoo Finance or news-feed availability.

## History
| Version | What changed |
|---|---|
| v0.0.1 | Added a basic response check. |
| v0.2.0 | Added readiness checks. |
| v0.4.0 | Readiness began checking local saved-data storage. |

## Related
[Friendly errors](./friendly-errors.md) · [Saved results](../data/smart-caching.md)

For engineers: [Core and API foundations](../../../../docs/architecture/lld/core-and-api-foundations.md)
