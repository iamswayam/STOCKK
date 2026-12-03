# API Interface

Owns API dependencies, pure-ASGI request middleware, problem-details mapping, response schemas, and read-only routes.
Allowed imports: FastAPI, standard library, application/domain contracts, and shared core.
Forbidden imports: agents and infrastructure; HTTP behavior does not belong in domain/application.
