from __future__ import annotations

from stockk.application.ports.market_data import MarketDataProvider
from stockk.application.ports.readiness import ReadinessProbe
from stockk.core.config import Settings
from stockk.infrastructure.market_data.cache import (
    MarketDataCacheReadinessProbe,
    SQLiteMarketDataCache,
)
from stockk.infrastructure.market_data.cached_provider import CachedMarketDataProvider
from stockk.infrastructure.market_data.throttle import ThrottledMarketDataProvider
from stockk.infrastructure.market_data.yahoo_provider import YahooMarketDataProvider


def build_market_data(
    settings: Settings,
) -> tuple[MarketDataProvider, tuple[ReadinessProbe, ...]]:
    cache = SQLiteMarketDataCache(settings.market_data_cache_path)
    yahoo_provider = YahooMarketDataProvider()
    throttled_provider = ThrottledMarketDataProvider(
        yahoo_provider,
        min_interval_seconds=settings.provider_min_interval_seconds,
        max_retries=settings.provider_max_retries,
        cooldown_seconds=settings.provider_cooldown_seconds,
    )
    cached_provider = CachedMarketDataProvider(
        throttled_provider,
        cache,
        quote_ttl_seconds=settings.quote_ttl_seconds,
        history_ttl_seconds=settings.history_ttl_seconds,
        fundamentals_ttl_seconds=settings.fundamentals_ttl_seconds,
    )
    probe: ReadinessProbe = MarketDataCacheReadinessProbe(cache)
    return cached_provider, (probe,)
