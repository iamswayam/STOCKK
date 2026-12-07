from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import cast

from fastapi import FastAPI

from stockk.agents.research_agent import ResearchAgent
from stockk.application.ports.fundamentals import FundamentalsProvider
from stockk.application.ports.instrument_directory import InstrumentDirectory
from stockk.application.ports.language_model import LanguageModel
from stockk.application.ports.live_feed import LiveFeed
from stockk.application.ports.market_data import MarketDataProvider
from stockk.application.ports.news import NewsProvider
from stockk.application.ports.readiness import ReadinessProbe
from stockk.application.services.live_quotes import LiveQuoteHub
from stockk.bootstrap.market_data import build_market_data
from stockk.bootstrap.news import build_news
from stockk.core.config import Settings, get_settings
from stockk.core.logging import configure_logging
from stockk.infrastructure.llm.chain import LanguageModelChain
from stockk.infrastructure.llm.gemini import GeminiLanguageModel
from stockk.infrastructure.llm.groq import GroqLanguageModel
from stockk.infrastructure.llm.usage import LlmUsageStore
from stockk.interfaces.api.errors import register_exception_handlers
from stockk.interfaces.api.middleware import RequestIDMiddleware
from stockk.interfaces.api.routers.agent import router as agent_router
from stockk.interfaces.api.routers.fundamentals_news import (
    router as fundamentals_news_router,
)
from stockk.interfaces.api.routers.health import router as health_router
from stockk.interfaces.api.routers.live_market import router as live_market_router
from stockk.interfaces.api.routers.market_data import router as market_data_router


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    feed = cast(LiveFeed | None, app.state.live_feed)
    hub = cast(LiveQuoteHub | None, app.state.live_quote_hub)
    if feed is not None:
        await feed.start()
    if hub is not None:
        await hub.start()
    try:
        yield
    finally:
        if hub is not None:
            await hub.stop()
        if feed is not None:
            await feed.stop()


def create_app(
    settings: Settings | None = None,
    market_data_provider: MarketDataProvider | None = None,
    readiness_probes: tuple[ReadinessProbe, ...] | None = None,
    fundamentals_provider: FundamentalsProvider | None = None,
    news_provider: NewsProvider | None = None,
    instrument_directory: InstrumentDirectory | None = None,
    live_feed: LiveFeed | None = None,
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
    from stockk.infrastructure.kotak.adapter import build_kotak

    configured_directory, configured_feed = build_kotak(configured_settings)
    instrument_directory = instrument_directory or configured_directory
    configured_live_feed = live_feed if live_feed is not None else configured_feed
    live_quote_hub = (
        LiveQuoteHub(configured_live_feed) if configured_live_feed is not None else None
    )
    app = FastAPI(
        title=f"{configured_settings.app_name} API",
        description="Agentic AI platform for Indian stock market research",
        version="0.1.0",
        lifespan=lifespan,
    )
    app.state.settings = configured_settings
    app.state.readiness_probes = configured_readiness_probes
    app.state.market_data_provider = market_data_provider
    app.state.fundamentals_provider = fundamentals_provider
    app.state.news_provider = news_provider
    app.state.instrument_directory = instrument_directory
    app.state.live_feed = configured_live_feed
    app.state.live_quote_hub = live_quote_hub
    app.state.broker_enabled = configured_settings.broker_enabled
    usage_store = LlmUsageStore(configured_settings.market_data_cache_path)
    providers: dict[str, LanguageModel] = {}
    if configured_settings.gemini_api_key is not None:
        api_key = configured_settings.gemini_api_key.get_secret_value()
        if api_key.strip():
            providers["gemini"] = GeminiLanguageModel(api_key, configured_settings.gemini_model)
    if configured_settings.groq_api_key is not None:
        api_key = configured_settings.groq_api_key.get_secret_value()
        if api_key.strip():
            providers["groq"] = GroqLanguageModel(api_key, configured_settings.groq_model)
    missing_keys = ("GEMINI_API_KEY", "GROQ_API_KEY") if not providers else ()
    chain = LanguageModelChain(
        providers=providers,
        order=(
            configured_settings.llm_primary_provider,
            configured_settings.llm_fallback_provider,
        ),
        daily_limits={
            "gemini": configured_settings.gemini_daily_limit,
            "groq": configured_settings.groq_daily_limit,
        },
        usage=usage_store,
        missing_keys=missing_keys,
    )
    app.state.research_agent = ResearchAgent(
        configured_settings,
        chain,
        usage_store,
        market_data_provider,
        fundamentals_provider,
        news_provider,
    )
    app.add_middleware(RequestIDMiddleware)
    register_exception_handlers(app)
    app.include_router(health_router)
    app.include_router(market_data_router)
    app.include_router(fundamentals_news_router)
    app.include_router(live_market_router)
    app.include_router(agent_router)
    return app
