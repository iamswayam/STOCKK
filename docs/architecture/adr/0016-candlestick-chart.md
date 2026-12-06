# ADR 0016 — Candlestick chart
## Status
Accepted.
## Context
The Overview needs daily OHLCV, responsive charts, and safe use of delayed and live prices.
## Decision
Use Lightweight Charts 5.3.0 (Apache-2.0), dynamically imported when the chart mounts.
Enable `attributionLogo`, show the package NOTICE text and TradingView link, and ship its LICENSE.
Update today's candle only from non-delayed `kotak-neo` ticks, using the tick's IST date and price.
Use Yahoo history as-is; delayed and Yahoo ticks never alter chart candles.
## Consequences
Candlesticks, close-line mode, and volume use daily OHLCV; history remains limited to five years.
Tick updates reuse the existing 250 ms batcher; browser verification covered static chart controls only.
