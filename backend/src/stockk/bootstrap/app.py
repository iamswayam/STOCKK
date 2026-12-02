from fastapi import FastAPI

from stockk.interfaces.api.routers.health import router as health_router


def create_app() -> FastAPI:
    app = FastAPI(
        title="STOCKK API",
        description="Agentic AI platform for Indian stock market research",
        version="0.1.0",
    )
    app.include_router(health_router)
    return app
