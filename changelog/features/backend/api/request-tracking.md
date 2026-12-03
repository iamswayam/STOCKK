# Request tracking
Status: Active · Since: v0.2.0 · Last changed: v0.2.0

## What it does
Each request receives a reference that is returned in the response.
You can provide your own reference or use the one STOCKK creates.

## Why it matters
The reference helps connect a response to its service log entry.

## Try it
**PowerShell**
```powershell
Invoke-RestMethod "http://127.0.0.1:8000/health" -Headers @{"X-Request-ID"="demo-123"}
```
**curl**
```shell
curl -H "X-Request-ID: demo-123" "http://127.0.0.1:8000/health"
```

## Limits
The reference tracks one request; it does not identify a person or account.

## History
| Version | What changed |
|---|---|
| v0.2.0 | Added request references to responses and logs. |

## Related
[Friendly errors](./friendly-errors.md)

For engineers: [Core and API foundations](../../../../docs/architecture/lld/core-and-api-foundations.md)
