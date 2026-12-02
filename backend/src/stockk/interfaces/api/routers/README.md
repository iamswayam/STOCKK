# API Routers

Contains operational HTTP endpoints: `/health` for liveness and `/ready` for readiness.
Allowed imports: FastAPI, Python standard library, application contracts, and shared core.
Forbidden imports: agents, infrastructure, and provider-specific behavior.
Keep future business routes under `/api/v1`; do not add any in S2.
