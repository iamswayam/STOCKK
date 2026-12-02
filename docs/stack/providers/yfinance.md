# yfinance

STOCKK uses yfinance for read-only quotes, daily price history, and fundamentals through the S4/S5
infrastructure adapter. It is an unofficial access path to Yahoo Finance, requires no API key, can
be rate-limited or changed without notice, and is not a guaranteed-data or investment-advice service.

The gateway uses `Ticker.fast_info`, daily history, and exactly one `Ticker.info` read for a
fundamentals request. The heavy fundamentals response is saved for 24 hours. Yahoo provides no
reliable snapshot date for these fields, so `as_of` is the injected retrieval clock and `period_end`
is absent. The S5 LLD documents the observed yfinance 1.8.0 ratio values and normalization.

Provider symbols and pandas conversion are isolated in infrastructure. The default tests are
offline; the RELIANCE live smoke is separately marked and must not be retried after invocation.
Verify Yahoo Finance terms, limits, and redistribution restrictions before use.
