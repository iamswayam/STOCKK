# API Interface

Owns API dependencies, pure-ASGI request middleware, problem-details mapping, and route packages.
Allowed imports: FastAPI, standard library, application/domain contracts, and shared core.
Forbidden imports: agents and infrastructure; HTTP behavior does not belong in domain/application.
