from fastapi import FastAPI

from stockk.core.config import Settings, get_settings
from stockk.core.logging import configure_logging
from stockk.interfaces.api.errors import register_exception_handlers
from stockk.interfaces.api.middleware import RequestIDMiddleware
from stockk.interfaces.api.routers.health import router as health_router


def create_app(settings: Settings | None = None) -> FastAPI:
    configured_settings = settings if settings is not None else get_settings()
    configure_logging(configured_settings)
    app = FastAPI(
        title=f"{configured_settings.app_name} API",
        description="Agentic AI platform for Indian stock market research",
        version="0.1.0",
    )
    app.state.settings = configured_settings
    app.state.readiness_probes = ()
    app.add_middleware(RequestIDMiddleware)
    register_exception_handlers(app)
    app.include_router(health_router)
    return app
