<div align="center">

# STOCKK

**Evidence-first market research for Indian equities.**<br>
Live data, honest limits, and an agent that has to show its sources.

<br>

[![CI](https://github.com/iamswayam/STOCKK/actions/workflows/ci.yml/badge.svg)](https://github.com/iamswayam/STOCKK/actions/workflows/ci.yml)
![License: MIT](https://img.shields.io/badge/license-MIT-1B1A17?style=flat-square)
![Status: pre-release](https://img.shields.io/badge/status-pre--release-9C7A2E?style=flat-square)
![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-22406A?style=flat-square)
![Frontend: Preact and TypeScript](https://img.shields.io/badge/frontend-Preact%20%2B%20TypeScript-22406A?style=flat-square)
![Broker access: read-only](https://img.shields.io/badge/broker-read--only-1B7A4B?style=flat-square)

<a href="#highlights">Highlights</a> ·
<a href="#agentic-research">Agentic research</a> ·
<a href="#architecture">Architecture</a> ·
<a href="#quick-start">Quick start</a> ·
<a href="#roadmap">Roadmap</a> ·
<a href="#safety-and-data">Safety and data</a>

</div>

<br>

<!--
Add two screenshots to docs/assets/ (terminal-light.png, terminal-dark.png),
then delete the comment markers around this block.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/terminal-dark.png">
    <img alt="STOCKK terminal: watchlist, candlestick chart and headlines" src="docs/assets/terminal-light.png" width="920">
  </picture>
</p>
-->

STOCKK is a quiet, fast research terminal for the Indian equity market. It streams live prices from your own broker account, draws candlestick charts, computes technical indicators, shows fundamentals and headlines, and keeps a record of where every number came from. An agent built on LangGraph is being added on top, with one rule: every claim it makes must cite evidence.

## Highlights

<table>
  <tr>
    <td width="33%" valign="top">
      <b>Live ticks</b><br>
      Second-by-second prices streamed from your Kotak Neo account to the browser. When the broker is not connected, STOCKK falls back to delayed Yahoo Finance data and says so on screen.
    </td>
    <td width="33%" valign="top">
      <b>Charts and technicals</b><br>
      Candlesticks with volume, plus RSI, MACD, moving averages, Bollinger bands, ATR and the 52-week range, all computed in code.
    </td>
    <td width="33%" valign="top">
      <b>Fundamentals and news</b><br>
      P/E, P/B, ROE, dividend yield, debt and size metrics, alongside market and company headlines. Links only, never article text.
    </td>
  </tr>
  <tr>
    <td valign="top">
      <b>Evidence for every number</b><br>
      Each figure carries its source and timestamp as an evidence record. Reports and agents must cite these records.
    </td>
    <td valign="top">
      <b>Agentic research</b> <sub>(Available)</sub><br>
      A LangGraph agent that plans, calls the tools above, and answers with citations. Free-tier language models with automatic fallback.
    </td>
    <td valign="top">
      <b>Light by design</b><br>
      About 19 KB gzip of app JavaScript on first load, one typeface, no component kit, and light and dark themes.
    </td>
  </tr>
</table>

## Status

| Area | Capability | Status |
|---|---|---|
| Market data | Live quotes over Server-Sent Events (Kotak Neo), delayed fallback (Yahoo Finance) | Available |
| Market data | Symbol search across NSE and BSE from the broker's instrument list | Available |
| Charts | Daily candlesticks with volume, Candles and Line modes, 1M to 5Y ranges | Available |
| Analysis | Technical indicators with evidence records; fundamentals tab | Available |
| News | Market and company headlines (GDELT Project), headline and link only | Available |
| Agents | Research agent on LangGraph, chat panel, cited answers | Available |
| Market data | Index tiles (NIFTY 50, BANK NIFTY, SENSEX) | Planned |
| Charts | Intraday candles (1 to 60 minutes) | Planned |

## Agentic research

The agent answers questions such as "is RELIANCE overbought, and how do its fundamentals look?" by calling the same tools the interface uses, then writing findings that point back to evidence.

Read the [agent overview](docs/agents/overview.md) and [roadmap](docs/agents/roadmap.md).

```mermaid
flowchart LR
  Q(["Question"]) --> D["Decide"]
  D -->|needs data| T["Call a tool"]
  T --> D
  D -->|enough evidence| F["Draft findings"]
  F --> V{"Every claim cited?"}
  V -->|yes| A(["Answer with evidence"])
  V -->|no, retry once| F
```

Design rules for the agent:

- **LangGraph orchestrates; our own port talks to the model.** The graph is a small, readable loop. Language models sit behind an application port, so providers can be swapped without touching agent logic.
- **Tools are the product's own use cases:** quotes, price history summaries, technicals, fundamentals and headlines. Tool results are compact and carry evidence identifiers.
- **Cited or rejected.** The final answer is a structured report. The domain model refuses findings that cite evidence the run never collected.
- **Free tiers only, with a budget.** Gemini and Groq free tiers with automatic fallback, a hard limit on model calls per question, and a daily usage counter shown in the interface.
- **Read-only.** There are no order tools, now or planned.

## Architecture

STOCKK follows clean architecture. Dependencies point inward, and an import linter fails the build if a layer reaches where it should not.

```mermaid
flowchart LR
  subgraph Browser
    UI["Terminal UI<br/>Preact + TypeScript"]
  end
  subgraph Backend["FastAPI backend"]
    API["interfaces<br/>REST + SSE"]
    AG["agents<br/>LangGraph"]
    APP["application<br/>use cases + ports"]
    DOM["domain<br/>evidence, indicators"]
    INF["infrastructure<br/>adapters + cache"]
  end
  UI -->|REST and SSE| API
  API --> APP
  API --> AG
  AG --> APP
  APP --> DOM
  INF -.->|implements ports| APP
  INF --> K[("Kotak Neo<br/>live feed")]
  INF --> Y[("Yahoo Finance<br/>fallback")]
  INF --> G[("GDELT<br/>headlines")]
  INF --> L[("Gemini and Groq<br/>free tiers")]
```

| Layer | Responsibility | May import |
|---|---|---|
| `domain` | Pure rules: evidence, indicators, value objects (Decimal arithmetic) | Standard library only |
| `application` | Use cases and the ports that outside services implement | `domain` |
| `agents` | LangGraph graphs, nodes and prompts | `application`, `domain` |
| `infrastructure` | Broker, Yahoo, GDELT, model and cache adapters | `application`, `domain` |
| `interfaces` | HTTP routes, schemas and the SSE stream | `application`, `agents`, `domain` |
| `bootstrap` | The one place where everything is wired together | everything |

## Technology

| Area | Stack |
|---|---|
| Backend | Python, FastAPI, Uvicorn, pydantic-settings, structlog, SQLite cache (standard library) |
| Data | Kotak Neo SDK, yfinance, httpx, GDELT DOC API |
| Agents | LangGraph (in development), Gemini and Groq free tiers (planned) |
| Frontend | Preact, TypeScript, Vite, TradingView Lightweight Charts, Source Serif 4 |
| Quality | Ruff, mypy (strict), import-linter, pytest, GitHub Actions |

## Quick start

**Prerequisites:** [uv](https://docs.astral.sh/uv/), Node.js (current LTS) and Git. For live prices you also need a Kotak Neo account with Trade API access.

**1. Backend**

```bash
cd backend
uv sync
uv run uvicorn stockk.main:app
```

**2. Frontend** (in a second terminal)

```bash
cd frontend
npm ci
npm run dev
```

Open <http://localhost:5173>.

**3. Choose a data mode**

- **Delayed data, no broker needed:** set `STOCKK_BROKER_ENABLED=false` before starting the backend.
- **Live data:** copy `backend/.env.example` to `backend/.env` and fill in the broker values below. The file is ignored by Git and secrets are never logged.

| Variable | Purpose |
|---|---|
| `STOCKK_BROKER_ENABLED` | `true` for live data, `false` for delayed fallback only |
| `KOTAK_CONSUMER_KEY` | Trade API token generated in the Kotak Neo app |
| `KOTAK_MOBILE_NUMBER` | Registered mobile number, with country code |
| `KOTAK_UCC` | Your client ID |
| `KOTAK_MPIN` | Your MPIN |
| `KOTAK_TOTP_SECRET` | TOTP secret, used to log in automatically |
| `STOCKK_NEWS_SOURCE` | `gdelt` (default), `rss` or `none` |

Check the connection at `GET /api/v1/broker/status`. The top-right indicator in the interface shows whether prices are live or delayed.

<details>
<summary><b>Troubleshooting: Kotak login fails with SSLEOFError</b></summary>

<br>

On some Windows setups, Python's secure handshake with the broker's login host is dropped even though `curl` works. Restricting the key-exchange groups fixed it on the author's machine. Save the following as `no-pq.cnf` and point the `OPENSSL_CONF` environment variable at it:

```ini
openssl_conf = openssl_init

[openssl_init]
ssl_conf = ssl_sect

[ssl_sect]
system_default = system_default_sect

[system_default_sect]
Groups = X25519:P-256:P-384
```

Do not retry logins repeatedly while diagnosing. Repeated failed API logins can lock API access for a day.

</details>

## API

| Endpoint | Purpose |
|---|---|
| `GET /health`, `GET /ready` | Liveness and readiness |
| `GET /api/v1/broker/status` | Live or fallback mode, connection state, last error stage |
| `GET /api/v1/search?q=` | Symbol and company search |
| `GET /api/v1/stream?symbols=NSE:RELIANCE,...` | Server-Sent Events: ticks, status, heartbeat |
| `GET /api/v1/instruments/{exchange}/{symbol}/quote` | Latest quote with evidence |
| `GET /api/v1/instruments/{exchange}/{symbol}/history` | Daily open, high, low, close, volume |
| `GET /api/v1/instruments/{exchange}/{symbol}/technicals` | Indicators with signals and evidence |
| `GET /api/v1/instruments/{exchange}/{symbol}/fundamentals` | Fundamentals snapshot |
| `GET /api/v1/instruments/{exchange}/{symbol}/news`, `GET /api/v1/news` | Company and market headlines |

Interactive documentation is served at `/docs` while the backend runs.

## Repository layout

```text
STOCKK/
├── backend/          FastAPI service: domain, application, agents, infrastructure, interfaces
├── frontend/         Preact terminal interface
├── docs/             Architecture notes, decision records and the project checklist
├── changelog/        Plain-English release history
├── context-window/   Running project notes
├── scripts/          Repository tooling
└── AGENTS.md         Working rules for contributors and tools
```

Work happens on short-lived branches and pull requests. Every pull request must pass the `ci-gate` check: backend lint, types, architecture rules and tests, frontend type check, tests and build, and a commit-message policy.

## Roadmap

**Done**

- [x] Clean-architecture backend with enforced layer boundaries
- [x] Evidence-first domain model
- [x] Live quotes from Kotak Neo over SSE, with Yahoo Finance fallback
- [x] Symbol search, watchlist and candlestick charts with volume
- [x] Technical indicators and fundamentals
- [x] Market and company headlines
- [x] Research agent on LangGraph, with a chat panel and cited answers

**Next**

- [ ] Index tiles (NIFTY 50, BANK NIFTY, SENSEX) and a live-tick freshness indicator
- [ ] Intraday candles from the broker
- [ ] Budgeted web-search tool for the agent
- [ ] Supervisor with technical, fundamental and news analysts
- [ ] Saved research and portfolio context

The full history is in the [changelog](changelog/CHANGELOG.md), and decisions are recorded in [`docs/architecture/adr`](docs/architecture/adr).

## Safety and data

- **Read-only.** STOCKK never places, modifies or cancels orders. The broker integration is limited to market data.
- **Personal use.** Live data comes from your own broker account under personal API access. Do not host STOCKK publicly or redistribute broker data.
- **Free services only.** No paid API, no hosting spend. Secrets live in `backend/.env`, which is ignored by Git.
- **Honest data.** Free sources can be delayed, incomplete or unavailable. Every figure carries its source and timestamp, and missing values show as a dash instead of a guess.
- **Not investment advice.** STOCKK is a research and education tool. It is not a registered investment adviser, and its indicators and agent output are aids to your own judgement.

### Sources and credits

| Source | Used for | Terms |
|---|---|---|
| Kotak Neo Trade API | Live quotes, instrument list | Your own account, personal use |
| Yahoo Finance via yfinance | Delayed fallback, history, fundamentals | Unofficial; research and education |
| [GDELT Project](https://www.gdeltproject.org/) | Headlines and links | Free use with citation |
| [TradingView Lightweight Charts](https://www.tradingview.com/lightweight-charts/) | Candlestick charts | Apache-2.0, attribution shown on the chart |
| Source Serif 4 | Typeface | SIL Open Font License |

## License

Released under the [MIT License](LICENSE).

<br>

<p align="center"><sub>Built for clarity over noise.</sub></p>