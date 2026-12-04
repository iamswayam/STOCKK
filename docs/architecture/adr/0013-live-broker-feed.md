# ADR 0013 — Kotak Neo read-only live feed

## Status
Accepted by the owner; live credentials and connection remain unverified.

## Context
L1 needs live NSE/BSE quotes and symbol search without adding order execution or paid market data.
The owner has existing free Kotak Neo Trade API access. Zerodha Kite was rejected because its free
plan has no market data and its paid plan costs Rs 500 per month. A second login may affect an open
NiftyBot session; this risk is not yet verified.

## Decision
Use the official Kotak Neo SDK only for TOTP/MPIN authentication, scrip-master download, and market
data WebSocket. Keep all broker and WebSocket details in `infrastructure/kotak`; never call an
order, modify, cancel, or kill-switch operation. Keep the app local for personal use. Use cached
Yahoo quotes as delayed fallback whenever Kotak is off, connecting, or failed.

## Consequences
Broker access is disabled by default. Credentials remain in `backend/.env`; session tokens stay in
memory and SDK file logging is disabled. The owner must run the smoke script manually and avoid
running it while NiftyBot has an open trade.
