# STOCKK

**An agentic AI platform for Indian stock market research and decision support.**

STOCKK is being developed as a Python-based platform that brings market data, financial research, analytical tools, and AI-driven reasoning into a unified workflow.

The objective is to help users investigate stocks, understand market context, evaluate evidence, and make more informed decisions. The long-term direction includes portfolio intelligence and broker-connected trading workflows with independent risk controls and human approval.

> **Project status:** Early development. The current backend provides a working FastAPI application and health-check endpoint. The research, data, agent, database, and broker integrations are planned or under development.

---

## Vision

Build a reliable, extensible system for Indian equity-market research that combines:

- **Market intelligence** — access to relevant market and financial data.
- **Fundamental analysis** — evaluate company financials, business performance, and valuation.
- **Technical analysis** — calculate and interpret price, volume, and indicator-based signals.
- **News and event analysis** — understand relevant developments and their potential market impact.
- **AI-assisted research** — use LLMs and tools to investigate questions and synthesize evidence.
- **Portfolio intelligence** — support portfolio monitoring, exposure analysis, and risk evaluation.
- **Trading workflows** — eventually connect to supported brokers, with risk checks and explicit human approval before live order execution.

The focus is not simply to generate stock recommendations. It is to build a system where analysis is structured, evidence-grounded, and traceable.

## Current Implementation

| Area | Status |
|---|---|
| Python 3.12 project environment | Set up |
| `uv` dependency management | Set up |
| FastAPI application | Implemented |
| `/health` endpoint | Implemented |
| Interactive API documentation | Available through FastAPI |
| Gemini and Groq integrations | Dependencies installed; integration pending |
| LangGraph orchestration | Dependency installed; workflow pending |
| Kotak Neo integration | SDK installed; integration pending |
| PostgreSQL persistence | Dependencies installed; implementation pending |
| Market data and analysis | Planned |
| Frontend | Not yet implemented |

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.12+ | Primary backend language |
| FastAPI | API framework |
| Uvicorn | ASGI server |
| Pydantic | Data validation and typed application models |
| Pydantic Settings | Environment-based application configuration |
| LangChain | LLM and tool integration |
| LangGraph | Stateful agent workflow orchestration |
| Google Gemini | Primary LLM provider |
| Groq | Fallback LLM provider |
| Kotak Neo SDK | Planned broker integration |
| PostgreSQL | Planned persistent application storage |
| SQLAlchemy | Database ORM and SQL toolkit |
| Psycopg | PostgreSQL driver |
| Pandas | Tabular financial data processing |
| NumPy | Numerical computation |
| HTTPX | HTTP client for external services |
| python-dotenv | Loading local environment variables |
| Ruff | Linting and code formatting |
| Pyright | Static type checking |
| Pytest | Automated testing |
| pytest-asyncio | Asynchronous test support |
| pytest-cov | Test coverage reporting |

## Project Structure

```text
STOCKK/
├── backend/
│   ├── src/
│   │   └── stockk/
│   │       ├── __init__.py
│   │       └── main.py
│   ├── .env.example
│   ├── pyproject.toml
│   ├── uv.lock
│   └── README.md
├── frontend/
├── docs/
└── .gitignore
```

The backend uses a `src/` layout. The frontend and documentation directories are reserved for future development.

## Getting Started

### Prerequisites

- Python 3.12 or later
- [uv](https://docs.astral.sh/uv/)
- Git

### 1. Clone the repository

```bash
git clone <REPOSITORY_URL>
cd STOCKK/backend
```

### 2. Install dependencies

```bash
uv sync
```

### 3. Configure environment variables

Create a local `.env` file using the example configuration:

```bash
copy .env.example .env
```

Add the required credentials and configuration values to `.env` when the corresponding integrations are implemented.

**Never commit `.env` or expose API keys, broker credentials, access tokens, or other secrets.**

### 4. Start the backend

```bash
uv run uvicorn stockk.main:app --reload
```

The development server runs at:

```text
http://127.0.0.1:8000
```

### 5. Verify the API

Health check:

```text
http://127.0.0.1:8000/health
```

Expected response:

```json
{
  "status": "healthy"
}
```

Interactive API documentation:

```text
http://127.0.0.1:8000/docs
```

## Development Checks

Run these commands from the `backend/` directory.

```bash
# Lint
uv run ruff check .

# Format
uv run ruff format .

# Type checking
uv run pyright

# Tests
uv run pytest

# Tests with coverage
uv run pytest --cov=stockk --cov-report=term-missing
```

## Engineering Principles

STOCKK is being developed around the following principles:

- **Evidence before conclusions:** analytical outputs should be grounded in relevant data and sources.
- **Typed boundaries:** validate external inputs and normalize third-party responses before using them internally.
- **Modular integrations:** keep market-data providers, LLM providers, and broker adapters behind clear interfaces.
- **Controlled execution:** LLMs must not directly access broker credentials or place live orders.
- **Independent risk checks:** trading actions must pass application-level risk controls.
- **Human approval:** live trade execution must require explicit user authorization.
- **Incremental architecture:** introduce complexity when the product requires it, not before.

## Development Direction

The project will evolve incrementally:

1. Establish the backend foundation and configuration.
2. Integrate market-data sources and normalize financial data.
3. Implement fundamental and technical analysis capabilities.
4. Build the initial tool-using AI agent with LangGraph.
5. Add news research, evidence handling, and risk analysis.
6. Introduce portfolio capabilities and persistent storage.
7. Integrate broker workflows with independent validation and human approval.
8. Develop the frontend and complete end-to-end workflows.

These are development goals, not claims of existing functionality.

---

**STOCKK — Research with evidence. Reason with context. Execute with control.**