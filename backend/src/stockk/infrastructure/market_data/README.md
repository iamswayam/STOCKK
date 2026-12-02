# Market Data Infrastructure

Contains the yfinance gateway, Yahoo symbol mapping, provider adapter, request throttle, and SQLite-backed cache.
Only `yahoo_gateway.py` imports yfinance/pandas; adapters expose domain objects and application ports.
