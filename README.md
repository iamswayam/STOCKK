# STOCKK

**Evidence-driven intelligence for the Indian equity markets.**

STOCKK is an agentic AI platform for Indian stock market research and decision support. It is being developed to bring market data, financial fundamentals, technical signals, news, and portfolio context into a unified analytical workflow.

The objective is not to build another stock chatbot. STOCKK is designed around structured market data, verifiable evidence, contextual reasoning, and controlled execution.

> Research with evidence. Reason with context. Execute with control.

## Project Status

**Early development — backend foundation**

The initial backend foundation is in place. The project is currently focused on establishing the application structure, configuration, API layer, and integration boundaries before expanding into market intelligence and agent workflows.

| Area | Status |
|---|---|
| Python backend foundation | Implemented |
| FastAPI application | Implemented |
| Health endpoint | Implemented |
| Dependency and environment management | Configured |
| Linting, formatting and static type checking | Configured |
| Automated testing infrastructure | Configured |
| LLM provider integration | Planned |
| Market data integrations | Planned |
| Agent orchestration | Planned |
| Fundamental and technical analysis | Planned |
| Portfolio intelligence | Planned |
| Broker integration and execution controls | Planned |

## Engineering Stack

| Component | Technology | Responsibility |
|---|---|---|
| Backend API | FastAPI | Application and API layer |
| Runtime | Python 3.12 | Core application runtime |
| Agent orchestration | LangGraph | Stateful agent workflows |
| LLM integration | LangChain | Provider abstraction and model integration |
| Primary LLM | Google Gemini | Language reasoning |
| Fallback LLM | Groq | Secondary model provider |
| Market calculations | Pandas, NumPy | Data processing and quantitative operations |
| Validation | Pydantic | Typed configuration and data validation |
| Database | PostgreSQL | Persistent application data |
| ORM | SQLAlchemy | Database interaction |
| Database driver | Psycopg | PostgreSQL connectivity |
| Broker integration | Kotak Neo SDK | Planned broker connectivity |
| HTTP client | HTTPX | External service communication |
| Package management | uv | Dependency and environment management |
| Quality | Ruff, Pyright, Pytest | Linting, formatting, static analysis and testing |

## Architecture Direction

STOCKK is being developed with clear boundaries between data acquisition, analytical processing, agent reasoning, and execution.

The intended architecture separates:

- **Data layer** — market prices, financial statements, corporate announcements, news, and other relevant sources.
- **Analysis layer** — fundamental metrics, technical indicators, financial calculations, and risk evaluation.
- **Agent layer** — contextual reasoning, tool selection, and multi-step analytical workflows.
- **Application layer** — API endpoints, configuration, persistence, and orchestration.
- **Execution layer** — broker connectivity, order validation, risk controls, and user-authorized actions.

The architecture will evolve incrementally. Components will be introduced when they solve a concrete requirement rather than adding infrastructure prematurely.

## Core Engineering Principles

- **Evidence-first analysis:** Analytical outputs should be traceable to their underlying data and sources.
- **Deterministic calculations:** Financial calculations and quantitative indicators should be implemented and validated in application code, not delegated to language models.
- **Controlled agent autonomy:** Agents may reason and invoke approved tools, but must operate within defined application boundaries.
- **Provider isolation:** LLM and market-data providers should be replaceable without coupling the entire application to a single vendor.
- **Typed interfaces:** External inputs, normalized data, and application boundaries should have explicit validation and contracts.
- **Execution safety:** Live trading must be governed by independent risk checks and explicit user authorization. LLMs must not have unrestricted access to broker credentials or order execution.
- **Incremental architecture:** Prefer modular, testable components over premature distributed systems or unnecessary abstractions.

## Repository Structure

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
└── .gitignore
```

The backend follows a `src/` layout. Additional application modules and supporting infrastructure will be introduced as the system develops.

## Getting Started

### Prerequisites

- Python 3.12
- [uv](https://docs.astral.sh/uv/)
- Git

### Setup

```bash
git clone https://github.com/iamswayam/STOCKK.git
cd STOCKK/backend

uv sync
```

Create a local environment file:

**Windows (Command Prompt):**

```cmd
copy .env.example .env
```

Configure the required environment variables in `.env` before enabling external integrations.

### Run the API

```bash
uv run uvicorn stockk.main:app --reload
```

The development server starts at:

```text
http://127.0.0.1:8000
```

API documentation:

```text
http://127.0.0.1:8000/docs
```

Health check:

```text
http://127.0.0.1:8000/health
```

## Development Checks

Run from the `backend/` directory.

```bash
# Lint
uv run ruff check .

# Format
uv run ruff format .

# Static type checking
uv run pyright

# Tests
uv run pytest

# Test coverage
uv run pytest --cov=stockk --cov-report=term-missing
```

## Development Roadmap

Development is organized around establishing reliable capabilities before introducing execution autonomy.

1. **Backend foundation** — application configuration, API structure, logging, and error handling.
2. **Market data layer** — provider interfaces, data normalization, instrument metadata, and historical market data.
3. **Agent workflow** — LangGraph orchestration, tool contracts, state management, and LLM integration.
4. **Analytical capabilities** — fundamental analysis, technical indicators, news context, and risk evaluation.
5. **Portfolio intelligence** — holdings context, exposure analysis, and portfolio-level insights.
6. **Broker integration** — authenticated connectivity, order lifecycle handling, and independent execution safeguards.
7. **Controlled automation** — human-approved trading workflows and progressively more autonomous capabilities.

## License

STOCKK is released under the [MIT License](LICENSE).