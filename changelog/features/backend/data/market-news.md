# Market headlines
Status: Active · Since: v0.5.0 · Last changed: v0.5.0

## What it does
You can request recent headlines for one company or for the market as a whole.
Each result includes its title, publisher, date, and a link to the original page.

## Why it matters
You can see relevant news links without treating article text as verified research.

## Try it
**PowerShell**
```powershell
Invoke-RestMethod "http://127.0.0.1:8000/api/v1/news?limit=10"
Invoke-RestMethod "http://127.0.0.1:8000/api/v1/instruments/NSE/RELIANCE/news?limit=10"
```
**curl**
```shell
curl "http://127.0.0.1:8000/api/v1/news?limit=10"
curl "http://127.0.0.1:8000/api/v1/instruments/NSE/RELIANCE/news?limit=10"
```

## Limits
Only titles and links are returned. No evaluated feed was enabled because automated-use permission
was not confirmed; a permitted feed must be configured before results are available.

## History
| Version | What changed |
|---|---|
| v0.5.0 | Added configured company-specific and market-wide headline retrieval. |

## Related
[Source notes](../research/evidence-records.md) · [Saved results](./smart-caching.md)

For engineers: [Fundamentals and news LLD](../../../../docs/architecture/lld/fundamentals-and-news.md)
