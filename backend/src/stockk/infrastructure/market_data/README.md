# Market Data Infrastructure

Contains the yfinance gateway, Yahoo quote/history/fundamentals adapter, request throttle, and SQLite cache.
Only `yahoo_gateway.py` imports yfinance; one throttle instance serializes every Yahoo operation.
Adapters expose domain values and application ports; cache-aside behavior is shared with news.
