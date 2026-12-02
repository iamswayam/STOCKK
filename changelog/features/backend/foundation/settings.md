# Settings
Status: Active · Since: v0.2.0 · Last changed: v0.5.0

## What it does
STOCKK reads its runtime options from environment settings.
You can configure the service, local saved-data location, market data timing, and approved news feeds.

## Why it matters
The same application can be adjusted for local use without changing its code.

## Limits
No news feed is enabled by default because automated-use permission was not confirmed for the feeds reviewed.

## History
| Version | What changed |
|---|---|
| v0.2.0 | Added application and logging settings. |
| v0.4.0 | Added market data retention and request timing options. |
| v0.5.0 | Added fundamentals, news, and feed-fetch options. |

## Related
[Saved results](../data/smart-caching.md) · [Market headlines](../data/market-news.md)

For engineers: [Configuration](../../../../backend/README.md) · [Fundamentals and news LLD](../../../../docs/architecture/lld/fundamentals-and-news.md)
