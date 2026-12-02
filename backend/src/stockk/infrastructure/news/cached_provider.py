from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, datetime

from stockk.application.ports.market_data import Sourced
from stockk.application.ports.news import NewsProvider
from stockk.domain.market.instrument import Instrument
from stockk.domain.news.news_item import NewsItem
from stockk.infrastructure.caching.cache_aside import cache_aside
from stockk.infrastructure.market_data.cache import SQLiteMarketDataCache


def _utc_now() -> datetime:
    return datetime.now(UTC)


class CachedNewsProvider:
    def __init__(
        self,
        provider: NewsProvider,
        cache: SQLiteMarketDataCache,
        *,
        ttl_seconds: int,
        clock: Callable[[], datetime] = _utc_now,
    ) -> None:
        self._provider = provider
        self._cache = cache
        self._ttl_seconds = ttl_seconds
        self._clock = clock
        self.name = provider.name

    async def get_news(
        self, instrument: Instrument | None, limit: int
    ) -> Sourced[tuple[NewsItem, ...]]:
        instrument_key = instrument.key if instrument is not None else "MARKET"
        return await cache_aside(
            lambda: self._cache.get_news(instrument, limit),
            lambda: self._provider.get_news(instrument, limit),
            lambda sourced, ttl: self._cache.store_news(instrument, limit, sourced, ttl),
            ttl_seconds=self._ttl_seconds,
            clock=self._clock,
            kind="news",
            instrument_key=instrument_key,
        )
