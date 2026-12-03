from __future__ import annotations

from collections.abc import Callable
from datetime import UTC, date, datetime
from typing import Protocol

from stockk.application.ports.fundamentals import FundamentalsProvider
from stockk.application.ports.market_data import MarketDataProvider, Sourced
from stockk.domain.market.fundamentals import FundamentalsSnapshot
from stockk.domain.market.instrument import Instrument
from stockk.domain.market.price_bar import PriceBar
from stockk.domain.market.quote import Quote
from stockk.infrastructure.caching.cache_aside import cache_aside
from stockk.infrastructure.market_data.cache import SQLiteMarketDataCache


class _YahooProvider(MarketDataProvider, FundamentalsProvider, Protocol): ...


def _utc_now() -> datetime:
    return datetime.now(UTC)


class CachedMarketDataProvider:
    def __init__(
        self,
        provider: _YahooProvider,
        cache: SQLiteMarketDataCache,
        *,
        quote_ttl_seconds: int,
        history_ttl_seconds: int,
        fundamentals_ttl_seconds: int = 86400,
        clock: Callable[[], datetime] = _utc_now,
    ) -> None:
        self._provider = provider
        self._cache = cache
        self._quote_ttl = quote_ttl_seconds
        self._history_ttl = history_ttl_seconds
        self._fundamentals_ttl = fundamentals_ttl_seconds
        self._clock = clock
        self.name = provider.name

    async def get_quote(self, instrument: Instrument) -> Sourced[Quote]:
        return await cache_aside(
            lambda: self._cache.get_quote(instrument),
            lambda: self._provider.get_quote(instrument),
            lambda sourced, ttl: self._cache.store_quote(sourced, ttl),
            ttl_seconds=self._quote_ttl,
            clock=self._clock,
            kind="quote",
            instrument_key=instrument.key,
        )

    async def get_price_history(
        self, instrument: Instrument, start: date, end: date
    ) -> Sourced[tuple[PriceBar, ...]]:
        return await cache_aside(
            lambda: self._cache.get_history(instrument, start, end),
            lambda: self._provider.get_price_history(instrument, start, end),
            lambda sourced, ttl: self._cache.store_history(instrument, start, end, sourced, ttl),
            ttl_seconds=self._history_ttl,
            clock=self._clock,
            kind="history",
            instrument_key=instrument.key,
        )

    async def get_fundamentals(self, instrument: Instrument) -> Sourced[FundamentalsSnapshot]:
        return await cache_aside(
            lambda: self._cache.get_fundamentals(instrument),
            lambda: self._provider.get_fundamentals(instrument),
            lambda sourced, ttl: self._cache.store_fundamentals(sourced, ttl),
            ttl_seconds=self._fundamentals_ttl,
            clock=self._clock,
            kind="fundamentals",
            instrument_key=instrument.key,
        )
