# yfinance

STOCKK uses yfinance for read-only quotes and daily price history through the S4 infrastructure
adapter. It is an unofficial access path to Yahoo Finance, requires no API key, can be rate-limited
or changed without notice, and must not be treated as an investment-advice or guaranteed-data
service.

The gateway uses `Ticker.fast_info` and daily history; it does not call `Ticker.info`. Provider
symbols and DataFrame conversion are isolated in infrastructure. The default tests are offline;
run the explicit live smoke test with `uv run pytest -m live` when a network check is intended.
Verify Yahoo Finance terms, limits, and redistribution restrictions before use.
