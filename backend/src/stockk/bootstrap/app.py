from typing import cast

from fastapi import FastAPI

from stockk.application.ports.fundamentals import FundamentalsProvider
from stockk.application.ports.market_data import MarketDataProvider
from stockk.application.ports.news import NewsProvider
from stockk.application.ports.readiness import ReadinessProbe
from stockk.bootstrap.market_data import build_market_data
from stockk.bootstrap.news import build_news
from stockk.core.config import Settings, get_settings
from stockk.core.logging import configure_logging
from stockk.interfaces.api.errors import register_exception_handlers
from stockk.interfaces.api.middleware import RequestIDMiddleware
from stockk.interfaces.api.routers.fundamentals_news import (
    router as fundamentals_news_router,
)
from stockk.interfaces.api.routers.health import router as health_router
from stockk.interfaces.api.routers.market_data import router as market_data_router


def create_app(
    settings: Settings | None = None,
    market_data_provider: MarketDataProvider | None = None,
    readiness_probes: tuple[ReadinessProbe, ...] | None = None,
    fundamentals_provider: FundamentalsProvider | None = None,
    news_provider: NewsProvider | None = None,
) -> FastAPI:
    configured_settings = settings if settings is not None else get_settings()
    configure_logging(configured_settings)
    if market_data_provider is None:
        configured_provider, configured_probes = build_market_data(configured_settings)
        market_data_provider = configured_provider
        configured_readiness_probes = (
            readiness_probes if readiness_probes is not None else configured_probes
        )
    else:
        configured_readiness_probes = readiness_probes or ()
    if fundamentals_provider is None:
        fundamentals_provider = cast(FundamentalsProvider, market_data_provider)
    if news_provider is None:
        news_provider = build_news(configured_settings)
    app = FastAPI(
        title=f"{configured_settings.app_name} API",
        description="Agentic AI platform for Indian stock market research",
        version="0.1.0",
    )
    app.state.settings = configured_settings
    app.state.readiness_probes = configured_readiness_probes
    app.state.market_data_provider = market_data_provider
    app.state.fundamentals_provider = fundamentals_provider
    app.state.news_provider = news_provider
    app.add_middleware(RequestIDMiddleware)
    register_exception_handlers(app)
    app.include_router(health_router)
    app.include_router(market_data_router)
    app.include_router(fundamentals_news_router)
    return app
