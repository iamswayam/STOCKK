from typing import cast

from fastapi import Request

from stockk.application.ports.fundamentals import FundamentalsProvider
from stockk.application.ports.market_data import MarketDataProvider
from stockk.application.ports.news import NewsProvider
from stockk.application.ports.readiness import ReadinessProbe
from stockk.core.config import Settings


def get_settings(request: Request) -> Settings:
    return cast(Settings, request.app.state.settings)


def get_readiness_probes(request: Request) -> tuple[ReadinessProbe, ...]:
    return cast(tuple[ReadinessProbe, ...], request.app.state.readiness_probes)


def get_market_data_provider(request: Request) -> MarketDataProvider:
    return cast(MarketDataProvider, request.app.state.market_data_provider)


def get_fundamentals_provider(request: Request) -> FundamentalsProvider:
    return cast(FundamentalsProvider, request.app.state.fundamentals_provider)


def get_news_provider(request: Request) -> NewsProvider:
    return cast(NewsProvider, request.app.state.news_provider)
