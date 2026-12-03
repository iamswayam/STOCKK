# Frontend

The frontend is a read-only dashboard for the backend's existing quote and headline endpoints.
It helps users organize a small watchlist and see market information with its source and limits.
F1 includes the shell, theme controls, search, watchlist quotes, headlines, and an About page.
Instrument detail, charts, fundamentals, and instrument-news pages are reserved for F2.

## Browser and API flow

```mermaid
flowchart LR
    Browser[Browser: React app and local assets] -->|relative /api and /health| Proxy[Vite dev proxy]
    Proxy -->|localhost only| API[FastAPI]
    API -->|provider ports| Data[Market and news adapters]
```

In development, Vite proxies `/api` and `/health` to the local FastAPI server. The target can be
overridden with `VITE_API_PROXY_TARGET`. The browser makes no direct requests to market providers,
font services, analytics, or hosting services.

## One quote

```mermaid
sequenceDiagram
    participant User
    participant Dashboard
    participant Query as TanStack Query
    participant Proxy as Vite proxy
    participant API as FastAPI
    participant Provider as Quote provider
    User->>Dashboard: Add an NSE/BSE symbol
    Dashboard->>Query: Request quote by instrument key
    Query->>Proxy: GET /api/v1/instruments/{exchange}/{symbol}/quote
    Proxy->>API: Forward to localhost
    API->>Provider: Read or use saved quote
    Provider-->>API: Price, cache flag, evidence and source
    API-->>Query: Typed JSON response
    Query-->>Dashboard: Quote card state
    Dashboard-->>User: Price, signed move, source and evidence ID
```

The dashboard isolates each quote card's loading and error state. Query defaults disable polling,
focus refetches, and reconnect refetches. Initial watchlist reads run with a maximum concurrency
of two; the user can request refresh after a 15-second cooldown.

## Layers

| Layer | Responsibility |
|---|---|
| `app/` | Router, global providers, and responsive application shell |
| `features/` | Search, watchlist, and dashboard-specific UI and API hooks |
| `shared/api/` | HTTP/problem response parsing, query keys, and generated OpenAPI types |
| `shared/ui/` | Reusable accessible controls, states, and market-value display |
| `shared/theme/` | Self-hosted font imports, theme tokens, global reset, and theme control |
| `shared/lib/` | Decimal string formatting, IST time display, and safe local storage |

Shared code does not import feature or app code. Features import other features only through their
public `index.ts` surface. Frontend import rules are checked with ESLint.
