# SQLite market-data cache

S4 uses Python's standard-library `sqlite3` module for a local cache; no database package or
service is required. Infrastructure owns the JSON serialization and creates a single WAL-mode
table keyed by market-data kind, instrument key, and date parameters.

This cache is ephemeral performance support, not durable research persistence. Its default file is
`.cache/stockk/market_data.sqlite`, ignored by Git; configure the path and quote/history TTLs with
the `STOCKK_MARKET_DATA_CACHE_PATH`, `STOCKK_QUOTE_TTL_SECONDS`, and
`STOCKK_HISTORY_TTL_SECONDS` settings. Blocking operations run in worker threads.
