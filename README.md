<div align="center">

# STOCKK

**Evidence-driven intelligence for the Indian equity markets.**

[![CI](https://github.com/iamswayam/STOCKK/actions/workflows/ci.yml/badge.svg)](https://github.com/iamswayam/STOCKK/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.12+](https://img.shields.io/badge/python-3.12%2B-blue.svg)](https://www.python.org/)
[![Status: pre-alpha](https://img.shields.io/badge/status-pre--alpha-lightgrey.svg)](docs/checklist/v1-checklist.md)
![Version: v0.6.0](https://img.shields.io/badge/version-v0.6.0-informational.svg)

</div>

## Why STOCKK

STOCKK is an agentic research platform for Indian equities. It is designed to combine market information, company fundamentals, and news into clear research with traceable evidence. The backend currently provides read-only quote, daily-history, fundamentals, and headline-news routes; Yahoo Finance access is unofficial and may be incomplete, rate-limited, or unavailable.

## Design principles

- **Evidence-first:** Research claims must point to verifiable sources.
- **Clear boundaries:** Domain and application rules stay independent of frameworks.
- **Framework-agnostic core:** Providers and orchestration remain behind defined boundaries.
- **Controlled execution:** V1 is research-only; no real order execution.

## Architecture

```mermaid
flowchart LR
    Interfaces[Interfaces] --> Application[Application]
    Agents[Agents] --> Application
    Application --> Domain[Domain]
    Infrastructure[Infrastructure] -. implements application ports .-> Application
    Bootstrap[Bootstrap] -. wires all components .-> Interfaces
    Bootstrap -. wires all components .-> Agents
    Bootstrap -. wires all components .-> Infrastructure
    Bootstrap -. wires all components .-> Application
```

## Repository map

| Path | Purpose |
|---|---|
| [`backend/`](backend/README.md) | Python API and environment configuration |
| [`frontend/`](frontend/README.md) | React dashboard and local API client |
| [`context-window/`](context-window/README.md) | Current stage snapshot and append-only handoff logs |
| [`docs/architecture/`](docs/architecture/README.md) | High-level design, LLD index, and ADRs |
| [`docs/checklist/`](docs/checklist/README.md) | Stage-by-stage v1 delivery scope |
| [`docs/stack/`](docs/stack/README.md) | Technology choices and adoption status |
| [`docs/engineering/`](docs/engineering/README.md) | Engineering and contribution workflow |
| [`changelog/`](changelog/README.md) | Plain-language product history and feature catalogue |

## Roadmap

See the [v1 checklist](docs/checklist/v1-checklist.md) for tasks and completion status.

| Stage | Focus |
|---|---|
| S0 | Foundation and governance |
| S1 | Architecture skeleton, tooling, and CI |
| S2 | Core configuration, logging, errors, request IDs, and readiness |
| S3 | Domain models and evidence |
| S4 | Market data port, adapter, and cache |
| S5 | Fundamentals and news adapters |
| S6 | LLM port, tracing, and fake LLM |
| S7 | Evidence-citing research agent |
| S8 | Multi-agent supervisor |
| S9 | Persistence and portfolio context |

## Quick start

Start the backend in PowerShell terminal 1 from the repository root:

```powershell
Set-Location .\backend
uv sync
uv run uvicorn stockk.main:app --reload
```

Start the frontend in PowerShell terminal 2:

```powershell
Set-Location .\frontend
npm ci
npm run dev
```

Open `http://127.0.0.1:5173`. The dashboard uses the local API proxy; run `uv run pytest` from
`backend/` to validate backend behavior. Research synthesis endpoints are not implemented yet. See
the [product changelog](changelog/CHANGELOG.md) for current capabilities.

## Contributing workflow

Read [AGENTS.md](AGENTS.md), the [engineering workflow](docs/engineering/workflow.md), and the [current context](context-window/CURRENT.md) before starting.

## Disclaimer

For research and educational use only. STOCKK does not provide investment advice and is not SEBI-registered.

## License

Released under the [MIT License](LICENSE).
